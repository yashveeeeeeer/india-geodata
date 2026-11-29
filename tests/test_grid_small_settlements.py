"""Validate settlement class selection and compatibility with existing centres."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('small_settlements', ROOT/'scripts/build-small-settlements.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SettlementSelection(unittest.TestCase):
    def test_classes_use_four_neighbours_and_exclude_centres_rural_and_suburbs(self):
        data = np.array([[22, 30, 23], [13, 22, 23], [21, 12, 11]], dtype=np.int16)
        result = module.patches(data, from_origin(0, 3000, 1000, 1000), box(0, 0, 3000, 3000))
        self.assertEqual(result.class_code.value_counts().to_dict(), {22: 2, 23: 1})
        self.assertEqual(sorted(result.source_cells), [1, 1, 2])
        self.assertTrue(result.feature_id.is_unique)
        again = module.patches(data, from_origin(0, 3000, 1000, 1000), box(0, 0, 3000, 3000))
        self.assertEqual(result.feature_id.tolist(), again.feature_id.tolist())

    def test_border_clipping_keeps_source_class_and_does_not_invent_population(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            data = np.full((100, 100), 11, dtype=np.int16)
            data[40:42, 40:42] = 23
            data[44:46, 44:46] = 22
            tif = tmp/'test.tif'
            with rasterio.open(tif, 'w', driver='GTiff', width=100, height=100, count=1,
                               crs='ESRI:54009', transform=from_origin(0,100000,1000,1000),
                               dtype='int16', nodata=-200) as dst:
                dst.write(data, 1)
            source = tmp/'source.zip'
            with zipfile.ZipFile(source, 'w') as archive:
                archive.write(tif, tif.name)
            empty = gpd.GeoDataFrame(geometry=[], crs='ESRI:54009')
            frame, report, excluded = module.build(source, box(40500, 54000, 47000, 61000), empty, empty.to_crs(4326))
            self.assertEqual(len(frame), 2)
            self.assertEqual(excluded, [])
            self.assertEqual(frame.clipped_to_india.sum(), 1)
            self.assertEqual(report['raster_roundtrip_mismatched_cells'], 0)
            self.assertEqual(report['published_duplicate_geometries'], 0)
            self.assertAlmostEqual(frame.area_km2.sum(), 7.0, places=5)
            self.assertNotIn('population', frame.columns)
            self.assertTrue(frame.is_valid.all())

    def test_substantive_overlap_with_existing_centres_is_detected(self):
        frame = gpd.GeoDataFrame(geometry=[box(0,0,1000,1000)], crs='ESRI:54009')
        centre = gpd.GeoDataFrame(geometry=[box(500,0,1500,1000)], crs=frame.crs)
        self.assertEqual(module.overlap_area(frame, centre), 500000)


if __name__ == '__main__':
    unittest.main()
