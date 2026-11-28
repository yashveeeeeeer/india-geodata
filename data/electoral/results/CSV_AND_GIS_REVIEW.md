# CSV coverage and available polygon review -- 29 November 2026

Publish all existing TCPD and Bhavnani contests in CSV, with source traceability
and explicit result and geometry statuses. GIS coverage includes verified
polygons only. Further historical reconstruction is outside this review.

## Complete contest tables

TCPD retains 64,649 contests and Bhavnani 39,710. A contest is one constituency
election, not one candidate or a distinct constituency. The archives overlap.
Historical source state names and fractional election years are preserved.

The CSV exporter accounts for every raw source contest exactly once and checks
state, year, seat number, constituency name and all populated winner values
against original records. Results with unresolved votes retain blank winner
fields and a reason. Sangha is retained without geometry. Contests with verified
geometry but unresolved outcomes appear once, not twice, in the CSV.

## Available contemporary polygons

The remaining records from 2009 onward with an absent boundary key were four
Surat North assembly contests across the archives and the TCPD 2021 Dadra and
Nagar Haveli parliamentary by-election. Other exclusions include name conflicts
and unresolved outcomes; absence from the winner layer is not always a missing
polygon.

DataMeet, Susewind and the inspected LGD assembly snapshot do not supply a
separately identified Gujarat AC 160 Surat North polygon. The Gujarat AC 159
Surat East feature cannot be substituted. The four Surat North records remain
in the CSV without a polygon. This is a bounded check of available sources, not
a claim that no other polygon exists anywhere.

The existing DataMeet parliamentary map contains Dadra and Nagar Haveli as
predecessor state/seat 1. ECI's
[16 March 2024 election schedule, section 17(A)](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2015227)
confirms the retained 2008 parliamentary extents following the UT merger.
ECI's [2021 by-election schedule](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1758829)
identifies the Dadra and Nagar Haveli contest in the merged UT.

The verified successor code 2 maps to predecessor code 1 for 2021-2023 only;
the constituency name must still agree. Reviewed spelling equivalence between
"Dadra and Nagar Haveli", "Dadra & Nagar Haveli" and the source's "Dadar & Nagar
Haveli" spelling also restores the same
numbered post-2008 seat in both archives. Source result labels and numbers stay
unchanged. No new polygon is fabricated or copied from a different vintage.
The existing DataMeet attribution and CC BY-SA 2.5 India terms remain attached.

## Delivery

Choose **Results & votes**, then **TCPD** or **Bhavnani**, then **CSV results**
for the complete table, or **GIS data** for verified spatial coverage. The
complete CSV is also included as `results.csv` inside each GIS ZIP. Detailed
checks are retained in downloadable metadata and repository reports.
