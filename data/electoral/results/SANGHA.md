# Sangha constituency representation

Sangha (Sikkim assembly constituency 32) has no geographical boundary.
The Chief Electoral Officer, Sikkim, states this explicitly in the
[official Sangha information poster](https://ceo.sikkim.gov.in/Home/ElectionLinkDesc?EID=10013).
Its electorate consists of registered members of the monastic community across
the state. The [official constituency map](https://ceo.sikkim.gov.in/Home/ElectionLinkDesc?EID=10041)
shows territorial constituencies 1-31. Section 25A of the
[Representation of the People Act, 1950](https://www.indiacode.nic.in/indiacode/handle/123456789/1663?view_type=search)
defines eligibility for the Sangha electoral roll through recognised monasteries.

## Download representation

Sangha results are included in the `nonterritorial_results` GeoPackage attribute
table and `nonterritorial-results.csv` within each applicable GIS download.
The records retain candidate, party, votes, election identifiers and source-row
references. Their `geometry_status` is `not_applicable_nonterritorial` and their
`boundary_id` is null. The `geography_source` field links to the official poster.
Unresolved outcomes retain their source-quality flags and blank winner attributes.

Sangha does not belong in an unmatched-boundary queue. Audit counts distinguish
non-territorial contests from territorial contests awaiting a boundary or result
resolution. Polygon coverage counts only territorial contests; total contest
counts still include Sangha. The polygon winners layer remains territorial.

The recent archive contains the 2024 Sangha result. TCPD contains nine Sangha
contests from 1979 to 2019, and Bhavnani contains eight from 1979 to 2014.
These archives overlap and should not be added together as distinct elections.

The state outline, a monastery building or a polling-station point would not be
a Sangha constituency boundary. Existing third-party land polygons labelled
Sangha remain excluded from analytical joins. No replacement polygon is created.

## Evidence and credits

Credit the Chief Electoral Officer, Sikkim, for the official poster and map,
and India Code / Legislative Department for the Act. Original election results
retain the credits and source terms listed in their collection metadata.
The official images were inspected directly, with their hashes recorded in
[sangha-provenance.json](sangha-provenance.json). Image bytes are not republished
in these downloads. Historical voter counts in the poster are not treated as
current electoral statistics.
