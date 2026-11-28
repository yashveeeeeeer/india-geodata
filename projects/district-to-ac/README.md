# District totals to Assembly Constituencies

The crosswalk allocates additive Census 2011 district totals to the Susewind 2014 AC reference geography in proportion to shared area. These are estimates under a uniform-density assumption. Nightlights are aggregated from raster pixels instead; they do not use this crosswalk.

The [one-page methods note](https://yashveeeeeeer.github.io/india-geodata/projects/district-to-ac/) explains the research basis and limitations. The generated crosswalk, district coverage and validation files live in [docs/projects/district-to-ac](../../docs/projects/district-to-ac/). Code stays in this repository.

## Apply the crosswalk

Install Python 3.12 and the pinned dependencies from the repository root:

```sh
python -m pip install -r requirements-constituency-data.txt
python scripts/district-to-ac.py apply --input district_totals.csv --crosswalk docs/projects/district-to-ac/district_to_ac_area_crosswalk.csv --coverage docs/projects/district-to-ac/district_coverage.csv --value total --output results
```

`district_totals.csv` needs `district_id,total`, one row per Census 2011 district for one year. Run each year separately. Code 0, unknown or repeated IDs, nulls and non-finite values are rejected. Allocate a rate's numerator and denominator separately; do not allocate percentages or medians as totals.

Outputs include `ac_estimates.csv`, `unallocated_district_values.csv`, Parquet copies and `validation.json`. `estimate` is blank if any intersecting district's input is absent. `allocated_from_available_districts` retains the partial calculation. Completeness of inputs does not establish completeness of the boundary coverage.

## Rebuild

Download [Susewind_Assembly_Constituencies_2014.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral/constituencies/Susewind_Assembly_Constituencies_2014.parquet) into `inputs/`. Its SHA-256 is `3b37011f4c5eaa5517aaeeca157ba42bb4c9d86834cf296fa1e061dc20b7ea1a`. The other boundary inputs are already in this repository.

```sh
python scripts/prepare-constituency-boundaries.py --ac inputs/Susewind_Assembly_Constituencies_2014.parquet --output results/geometry
python scripts/district-to-ac.py build --geometry results/geometry --output results/crosswalk
python scripts/verify-district-to-ac.py --geometry results/geometry --crosswalk results/crosswalk --output results/checks
python -m unittest discover -s tests -p test_constituency_data.py
```

Geometry is repaired in a prepared copy and areas are measured in EPSG:6933. Only same-state pairs qualify, using names from these boundary editions and the three aliases recorded in `validation.json`. Competing AC claims, gaps and cross-state intersections remain unallocated. Sangha has no territorial jurisdiction and is excluded. Source code 0 is retained in the coverage report but excluded from allocation inputs.

The current crosswalk has 8,699 district/AC intersections covering 4,074 target ACs. Puducherry AC 29 has no eligible district intersection. Of 641 district-source features, 185 have less than 99% usable coverage, including places without assemblies and code 0. These mismatches limit the estimates. The verification script checks 35 intersections using a different order of geometric operations and runs a national conservation check with explicitly synthetic totals. Both geometry calculations use GEOS; neither validates legal boundaries or small-area empirical accuracy.

## Sources and terms

- Districts: [DataMeet Census 2011](https://github.com/datameet/maps/tree/master/Districts), CC BY 2.5 India. The file has 640 district codes plus an unassigned code 0 feature.
- ACs: [Raphael Susewind, 2014 reference boundaries](https://doi.org/10.4119/unibi/2674065), CC BY-NC-SA 4.0; GeoParquet conversion from `ramSeraph/indian_admin_boundaries`. The source is incomplete.

The crosswalk retains the source attribution and CC BY-NC-SA 4.0 terms of the AC geometry. The repository's general license does not replace source-specific terms. Cite the method used, both boundary sources and the release version when reporting estimates.
