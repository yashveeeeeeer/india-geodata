import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('results', Path(__file__).resolve().parents[1] / 'scripts/electoral_results.py')
results = importlib.util.module_from_spec(spec)
spec.loader.exec_module(results)


class WinnerExtractTests(unittest.TestCase):
    def extract(self, rows):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'source.csv', Path(directory) / 'winners.csv'
            with source.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(['State Name', 'PC Name', 'Candidate Name', 'Party Name', 'Total'])
                writer.writerows(rows)
            return results.winners(source, output)

    def test_nota_footer_state_scope_and_margin(self):
        rows = [['State A', 'Same name', 'NOTA', 'NOTA', 100],
                ['State A', 'Same name', 'Winner', 'Party A', 80],
                ['State A', 'Same name', 'Second', 'Party B', 30],
                ['State B', 'Same name', 'Winner B', 'Party C', 40],
                ['State B', 'Same name', 'Second B', 'Party D', 25],
                ['Disclaimer', '', '', '', '']]
        winners = self.extract(rows)
        self.assertEqual(len(winners), 2)
        self.assertEqual(winners[0]['candidate'], 'Winner')
        self.assertEqual(winners[0]['margin'], 50)
        self.assertEqual(winners[1]['party'], 'Party C')

    def test_tied_leaders_are_not_silently_declared_winners(self):
        with self.assertRaises(ValueError):
            self.extract([['A', 'Seat', 'A', 'PA', 10], ['A', 'Seat', 'B', 'PB', 10]])

    def test_missing_seat_and_invalid_votes_fail(self):
        for row in [['', 'Seat', 'A', 'PA', 10], ['A', 'Seat', 'A', 'PA', -1], ['A', 'Seat', 'A', 'PA', 'NA']]:
            with self.assertRaises(ValueError):
                self.extract([row])
