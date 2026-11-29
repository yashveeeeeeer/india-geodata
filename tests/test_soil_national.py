"""Check national clipping without network access or production source data."""

import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_soil_national as build
import soil_bulk_density as soil


class NationalSoilTests(unittest.TestCase):
    def test_country_hole_source_nodata_and_band_order(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            cache, output = base/"cache", base/"output"
            cache.mkdir()
            output.mkdir()
            transform = Affine(250, 0, 0, 0, -250, 1000)
            geometry = Polygon([(0, 0), (1000, 0), (1000, 1000), (0, 1000)],
                               holes=[[(250, 250), (750, 250), (750, 750), (250, 750)]])
            layers = []
            for index, statistic in enumerate(soil.STATS):
                name = "fixture_" + statistic
                tile = cache/(name+".tif")
                values = np.arange(16, dtype="int16").reshape(4, 4) + 100 + index*20
                values[0, 0] = -32768
                with rasterio.open(tile, "w", driver="GTiff", width=4, height=4, count=1,
                                   dtype="int16", crs=soil.SOURCE_CRS, transform=transform, nodata=-32768) as dst:
                    dst.write(values, 1)
                vrt = f'''<VRTDataset rasterXSize="4" rasterYSize="4">
                  <SRS>{soil.SOURCE_CRS}</SRS><GeoTransform>0,250,0,1000,0,-250</GeoTransform>
                  <VRTRasterBand dataType="Int16" band="1"><NoDataValue>-32768</NoDataValue>
                  <SimpleSource><SourceFilename relativeToVRT="1">{tile.name}</SourceFilename>
                  <SourceBand>1</SourceBand><SrcRect xOff="0" yOff="0" xSize="4" ySize="4"/>
                  <DstRect xOff="0" yOff="0" xSize="4" ySize="4"/></SimpleSource></VRTRasterBand></VRTDataset>'''
                vrt_path = cache/(name+".vrt")
                vrt_path.write_text(vrt, encoding="utf-8")
                for path in (tile, vrt_path):
                    path.with_name(path.name+".source.json").write_text(json.dumps({"sha256": soil.sha256(path)}), encoding="utf-8")
                layers.append(dict(name=name, statistic=statistic, transform=transform,
                                   root=ET.fromstring(vrt), tiles=[tile.name]))
            window = build.native_window(geometry, transform)
            mask = build.country_mask(geometry, transform, window)
            self.assertEqual(int(mask.sum()), 12)
            receipt = build.build_depth("0-5cm", layers, geometry, mask, "boundary-fixture", cache, output)
            with rasterio.open(output/receipt["file"]) as dst:
                result = dst.read()
                self.assertEqual(dst.descriptions, tuple(soil.STATS))
                self.assertEqual(dst.tags(ns="IMAGE_STRUCTURE")["LAYOUT"], "COG")
                self.assertTrue(np.all(result[:, 1:3, 1:3] == -32768))
                self.assertTrue(np.all(result[:, 0, 0] == -32768))
                self.assertEqual(result[:, 0, 1].tolist(), [101, 121, 141, 161])
                self.assertEqual(dst.transform, transform)
            self.assertEqual(receipt["valid_pixels"], [11]*4)
            reused = build.build_depth("0-5cm", layers, geometry, mask, "boundary-fixture", cache, output)
            self.assertEqual(reused["sha256"], receipt["sha256"])
            with self.assertRaisesRegex(ValueError, "Existing build differs"):
                build.build_depth("0-5cm", layers, geometry, mask, "changed-boundary", cache, output)


if __name__ == "__main__":
    unittest.main()
