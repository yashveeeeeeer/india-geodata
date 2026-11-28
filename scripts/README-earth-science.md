# Glacier and earthquake snapshots

`fetch-earth-science.py` retrieves public, anonymous responses from GLIMS WFS and the USGS FDSN event service. It retains original response bytes, retrieval timestamps, query URLs and SHA-256 digests. No login, token or email address is needed.

The glacier source is the RGI 7.0 glacier product served by GLIMS, not the full multi-temporal GLIMS database. Its target epoch is approximately 2000. RGI regions 13, 14 and 15 cover the glacier-bearing area intersecting the repository's India outline. Sorted WFS pages are checked against the source's matched count, and identifiers must be unique across pages.

Request glacier coordinates in the service's native EPSG:3857 and reproject locally to EPSG:4326. GLIMS WFS rounds its EPSG:4326 response, introducing invalid polygons; native-coordinate responses preserve valid outlines. A checked example is `RGI2000-v7.0-G-13-07927`, which is valid in the native response and after local reprojection, but invalid in the service's EPSG:4326 response.

USGS queries start in 1900 and use consecutive five-year windows. The end is exclusive, in UTC. Each window is checked against an independent count request, and a request at the 20,000-event limit fails rather than silently truncating. No minimum magnitude is applied. Only `earthquake` events are requested.

Example for the first published snapshot:

```sh
python -m pip install -r requirements-electoral-gis.txt
python scripts/fetch-earth-science.py --output .cache/earth-science/sources-2026-11-29 --snapshot-date 2026-11-29 --earthquake-end 2026-11-28T22:00:00Z
python scripts/build-earth-science.py --sources .cache/earth-science/sources-2026-11-29 --output .cache/earth-science/release-2026-11-29 --release-tag earth-science-2026-11-29 --register
python scripts/validate-metadata.py
python scripts/generate-catalog.py
python -m unittest discover -s tests -p test_earth_science.py
node --test tests/earth-science-downloads.test.js
```

The build selects whole glacier polygons intersecting the country outline and flags cross-border shapes. Native glacier topology repairs are accepted only within 0.01 m boundary displacement and 0.01 square metres area change, and are flagged per row. Unresolved invalid shapes are withheld and listed in provenance. Earthquake epicentres must be covered by the country outline, excluding offshore events. Null magnitudes remain null. Different earthquake IDs at identical coordinates remain separate events. USGS depth is kept in `depth_km`; it must not be treated as GeoJSON altitude.

CSV, GeoPackage and GeoJSON exports are read back and checked for matching IDs and geometry. Each archive includes credits, reuse terms and provenance. The country mask is pinned to a Git revision and its original Git blob digest.

Publish only the compressed download files, their provenance files, `editions.json` and the original source-response archive as release assets. The website indexes the three user download formats, with CSV first. Source-response archives are reproducibility assets rather than extra catalog entries.

Use a fresh source directory for a new snapshot. Never replace an existing dated release asset. The registry retains older dates, refuses changed content under an existing edition ID, and does not add unchanged content as a new edition. Source catalogs may revise older observations, so repeating a request later is not a substitute for retaining the original response archive.

Source documentation and terms:

- [GLIMS data access](https://www.glims.org/glacierdata/index.php)
- [RGI 7.0 description and CC BY 4.0 policy](https://rgidata.org/user_guide/01_introduction.html)
- [RGI regional sources](https://rgidata.org/user_guide/05_description_by_region.html)
- [USGS API parameters](https://earthquake.usgs.gov/fdsnws/event/1/)
- [USGS public-domain and credit policy](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)
