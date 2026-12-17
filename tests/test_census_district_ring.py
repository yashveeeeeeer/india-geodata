"""Check the Census 2011 district correction using the original Git files."""

from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from census_district_ring import NAME, build, split_shell, verify


class CensusRing(unittest.TestCase):
    def test_export_and_original_components(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "districts"
            build(out)
            raw, cleaned = out / NAME, out / ("cleaned-" + NAME)
            verify(raw.read_bytes(), cleaned.read_bytes())
            with ZipFile(raw) as a, ZipFile(cleaned) as b:
                for ext in ["dbf", "prj"]:
                    member = "2011_Dist." + ext
                    self.assertEqual(a.read(member), b.read(member))
                self.assertEqual(set(a.namelist()) - set(b.namelist()),
                                 {"2011_Dist.sbx", "2011_Dist.sbn"})
                self.assertIn(b"CC BY 2.5 India", b.read("README.md"))
            with self.assertRaisesRegex(ValueError, "Invalid output"):
                self.reject_invalid(raw, cleaned)

    def reject_invalid(self, raw, cleaned):
        import io
        from struct import pack_into, unpack_from

        with ZipFile(cleaned) as archive:
            contents = {n: archive.read(n) for n in archive.namelist()}
        data = bytearray(contents["2011_Dist.shp"])
        offset = 2 * unpack_from(">i", contents["2011_Dist.shx"], 100 + 123 * 8)[0]
        start = offset + 8 + 44 + 5 * 4
        # Cross the exterior without changing record size or overall bounds.
        pack_into("<dd", data, start + 16 * 15, 79.5, 11.3)
        contents["2011_Dist.shp"] = data
        with io.BytesIO() as stream:
            with ZipFile(stream, "w") as target:
                for name, item in contents.items():
                    target.writestr(name, item)
            verify(raw.read_bytes(), stream.getvalue())

    def test_rejects_unexpected_rings(self):
        with self.assertRaisesRegex(ValueError, "repeated vertices"):
            split_shell([(0, 0), (0, 1), (1, 0), (0, 0)])
        with self.assertRaisesRegex(ValueError, "Unclosed ring"):
            split_shell([(0, 0), (0, 1), (1, 0)])
