# Electoral boundaries

[Choose a version and download](https://yashveeeeeeer.github.io/india-geodata/electoral/).

For votes, parties and winning candidates, see [election results](results/) or the [Results & votes tab](https://yashveeeeeeer.github.io/india-geodata/electoral/results/). The boundary versions below remain separate from those source tables.

These files cover different boundary editions. They are not a single current
national map. Election years, source updates and delimitation dates are recorded
separately. Original geometries remain unchanged.

- [Assembly files](assembly-constituencies/)
- [Parliamentary files](parliamentary-constituencies/)
- [Version index](../../docs/electoral/editions.json): downloads, source terms and SHA-256 hashes.
- [Validation CSV](../../docs/electoral/validation.csv) and [full audit](../../docs/electoral/validation.json).

## Delimitation dates

The third commission's framework is associated with the 1976 order. The fourth
commission was constituted in 2002; the 2008 orders were used for the 2009 Lok Sabha
election. There was no nationwide "2014 delimitation".

The 2008 transition was not uniform: Assam, Arunachal Pradesh, Manipur, Nagaland
and Jharkhand retained earlier arrangements; J&K followed separate orders.
Later changes include West Bengal's 2016 enclave adjustments, J&K 2022 and Assam
2023. Earlier maps also reflect state-specific changes and reorganisations.
Do not assign one national validity interval to every polygon.

Sources: [ECI orders](https://www.eci.gov.in/eci-publication/),
[2008 implementation and exceptions](https://sansad.in/getFile/rsnew/Committee_site/Committee_File/BillFile/Bill/18/76/rpa2022-2008.pdf?source=rajyasabha),
[J&K 2022](https://ceojk.nic.in/DELIMI_FINAL.htm),
[Assam 2023](https://www.eci.gov.in/Documents/Delimitation/DELIMITATIONASSAM_UPDATED.pdf).

## Reproduce

```bash
python -m pip install geopandas pyarrow
python scripts/audit-electoral-boundaries.py --local-gis /path/to/INDIA_GIS
```

Without `--local-gis`, the script downloads the existing release files. It reads
every geometry, checks CRS, extent, nulls, key uniqueness, validity and state
counts, and writes hashes and reports. The 65 historical state shapefiles are
also checked individually. It does not repair or reposition source geometry.
These structural checks do not establish legal or village-level accuracy.

New GeoJSON/GeoParquet derivatives preserve geometry and source attributes.
`is_constituency=false` identifies display-only regions; `geometry_valid` records
the source's validity. Never allocate statistics to a display-only region.
Sikkim's Sangha seat (32) has no territorial polygon, so its territorial map has
31 features. See the [ECI explanation](https://www.eci.gov.in/eci-publication/).

The historical AC author allows research use with attribution; the site links
directly to that download. Five 2026-reference AC files are linked to an external
mirror without a declared license; they are not republished under this project's
license. The original Assam results endpoint returned 404 at audit time.

```bash
gh release download electoral-boundaries-2026-11 -R yashveeeeeeer/india-geodata
gh release download electoral/constituencies -R yashveeeeeeer/india-geodata
```

## Before a district-to-AC crosswalk

Choose the target edition and district year; reconcile the complete seat roster,
state codes, missing geometry and invalid polygons; measure overlaps and coverage
against independent reference boundaries. A district name or LGD identifier is
not an allocation weight. None of these downloads is a finished crosswalk or an
AC nightlights panel.
