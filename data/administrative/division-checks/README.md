# Verification of five DataMeet division maps

The [download table](../divisions/#checked-division-maps-17-december-2026) pairs the originals with the derivatives. DataMeet contributors created the source maps from Census 2011 boundaries. The source edition dates are unverified. These repairs were made on 17 December 2026 and retain the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. They do not update administrative assignments.

The [file register](layers.csv) gives both SHA-256 values, row counts, adjacency pair counts and interior rings in the state union. [Changed rows](changes.csv) gives one-based source positions, the original error, geometry hashes, part counts and signed-ring area differences in square metres. Every previously valid feature retains its decoded coordinates, ring order and properties.

The builder decodes the original integer grid before converting to longitude and latitude. It splits linework into faces and tests each face against the original rings. Crossing an edge toggles the inside state. Retracing an edge twice cancels it. A separate check splits residual edges with rational arithmetic and requires the edges traversed an odd number of times to match. Every new vertex must be a unique intersection of original segments.

Cleaned files use unquantized TopoJSON coordinates so a fractional intersection need not be rounded to an integer. The files are consequently larger. A shared segment has one arc reference, reversed when needed. No other division is given a gap or an overlap by independently rounding its side of a crossing.

Two builds matched byte for byte. GDAL through Pyogrio and the TopoJSON client used on the site independently read all 28 features. The five original neighbour lists and all 37 adjacent pairs were preserved. No two output divisions within a state have positive-area overlap. The Gujarat and Tamil Nadu unions each have seven interior rings. These may represent genuine holes or source gaps. The edge check preserves the source fill without deciding which interpretation is correct.

In Haryana, the WGS 84 area diagnostic increases by about 11,455.37 m² for row 1 and decreases by the same amount for row 7. In Bihar the corresponding changes are about −7.92 m² and +7.92 m². These are paired crossings on shared arcs. The two Gujarat rows differ by about −8.68 and −162.01 m². The Karnataka and Tamil Nadu ring splits leave the diagnostic unchanged. An invalid ring has no unique area. The checks establish the even-odd interpretation of these maps, without claiming legal boundary accuracy.

Run from the repository root with Python 3.12, NumPy 2.5.5, Shapely 2.2.0 with GEOS 3.14.1 and Pyogrio 0.13.0. The input is the original TopoJSON from Git. Choose a new output directory.

```bash
python scripts/division_rings.py checked-divisions
python -m unittest discover -s tests -p test_division_rings.py
```
