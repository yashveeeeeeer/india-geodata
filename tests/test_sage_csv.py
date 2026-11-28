import gzip
import importlib.util
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

spec = importlib.util.spec_from_file_location('sage_csv', Path(__file__).resolve().parents[1] / 'scripts/build-sage-csv.py')
sage_csv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sage_csv)


class SageCsvTests(unittest.TestCase):
    def test_values_nulls_quotes_and_unlocated_rows_survive(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'votes.parquet', Path(directory) / 'votes.csv.gz'
            table = pa.table({'station_id': [1, 2, 3, 4, 5],
                              'candidate': ['A, "B"', '', None, 'नाम\nदूसरा', 'NA'],
                              'votes': [1.2345678901234567, None, -2.0, float('nan'), 0.0],
                              'latitude': [None, 20.123456789012345, None, None, None]})
            pq.write_table(table, source, row_group_size=2)
            self.assertEqual(sage_csv.export_csv(source, output), 5)
            with gzip.open(output, 'rt', encoding='utf-8') as stream:
                text = stream.read()
            self.assertIn('"A, ""B"""', text)
            self.assertIn('"नाम\nदूसरा"', text)
            self.assertIn('"NA"', text)

    def test_changed_or_extra_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'votes.parquet', Path(directory) / 'votes.csv.gz'
            pq.write_table(pa.table({'station_id': [1], 'votes': [42.0]}), source)
            for content in ['"station_id","votes"\n1,43\n', '"station_id","votes"\n1,42\n2,42\n']:
                with gzip.open(output, 'wt', encoding='utf-8', newline='') as stream:
                    stream.write(content)
                with self.assertRaises(AssertionError):
                    sage_csv.verify_csv(source, output)


if __name__ == '__main__':
    unittest.main()
