import importlib.util
from pathlib import Path
import unittest

import geopandas as gpd
from shapely.geometry import Point, box

spec = importlib.util.spec_from_file_location('coverage', Path(__file__).resolve().parents[1]/'scripts/build-aq-coverage.py')
coverage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage)


class BorderTests(unittest.TestCase):
    def test_border_tolerance_preserves_source_state_without_guessing_districts(self):
        states = gpd.GeoDataFrame({'fid':['1','2'],'name':['A','B']},geometry=[box(0,0,10000,10000),box(10000,0,20000,10000)],crs='EPSG:6933')
        points = gpd.GeoDataFrame({'id':['near','far'],'name':['Near border','Far from border'],'state':['A','A']},geometry=[Point(10500,5000),Point(15000,5000)],crs=states.crs)
        units = {sid:{'state':'2','district':'b'} for sid in ['near','far']}
        before = list(points.geometry)
        coverage.reconcile_borders(points, units, states, 2)
        self.assertEqual(units['near']['state'],'1')
        self.assertIsNone(units['near']['district'])
        self.assertEqual(units['near']['spatial_state'],'2')
        self.assertEqual(units['far'],{'state':'2','district':'b'})
        self.assertEqual(list(points.geometry),before)
        real, _, _ = coverage.disagreements(points, {k:v['state'] for k,v in units.items()}, states, 2)
        self.assertEqual([r[0] for r in real],['far'])


if __name__ == '__main__':
    unittest.main()
