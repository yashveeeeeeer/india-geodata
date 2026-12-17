During the last meetup event of [GeoHYD](https://www.meetup.com/GeoHYD/events/255665421/) at Gramener, we created Division level maps for 16 Indian states based on the 2011 census maps.

Districts are grouped as Divisions in most states. We've ignored those states that don’t have or don't report divisions.

Division level maps are useful for government officials to track performance indicators across sectors as part of their administrative duties.

We're releasing these maps for public use.

The curious can refer [the tutorial](https://docs.google.com/document/d/1MVF7sIh3GChQiS60pHs3hUP0RW3EPRqus72aGQ-DFeo/edit?usp=sharing) used to create these maps.

For queries, please contact [Bhanu K](talk2kish@gmail.com).

Notes:

- Properties are not consistent across these files. Please ignore everything other than state and division names.

## Checked division maps, 17 December 2026

Choose one version per state. The following copies correct invalid rings in the DataMeet maps, which were based on Census 2011 boundaries. Original files are unchanged. Use the source names to identify divisions. These maps do not establish present-day administrative boundaries.

| State | Divisions | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| Bihar | 9 | 2 | [TopoJSON](bihar.topo.json) | [TopoJSON](cleaned-bihar.topo.json) |
| Gujarat | 4 | 2 | [TopoJSON](gujarat-divisions.topo.json) | [TopoJSON](cleaned-gujarat-divisions.topo.json) |
| Haryana | 7 | 2 | [TopoJSON](haryana.topo.json) | [TopoJSON](cleaned-haryana.topo.json) |
| Karnataka | 4 | 1 | [TopoJSON](karnataka.topo.json) | [TopoJSON](cleaned-karnataka.topo.json) |
| Tamil Nadu | 4 | 1 | [TopoJSON](tamilnadu.topo.json) | [TopoJSON](cleaned-tamilnadu.topo.json) |

All 28 divisions are valid in the five checked files. The same pairs of divisions share a boundary before and after the repair. These copies retain DataMeet attribution under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [changes, area diagnostics and rebuild instructions](../division-checks/).

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-divisions/)
