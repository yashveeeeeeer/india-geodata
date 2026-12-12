---
layout: default
title: "Chamarajanagar station assignment correction"
description: "12 December 2026 correction to Hisar, Chamarajanagar and state air-quality aggregates."
permalink: /projects/air-quality/station-correction/
---

# Station assignment correction, 12 December 2026

The station named Urban, Chamarajanagar - KSPCB (`site_5124`) was incorrectly assigned to Hisar, Haryana, at the same coordinates as Hisar's own monitor (`site_5057`). The [publisher's dated roster](https://github.com/xKDR/Air-Quality-Database/blob/d32fe8f1f015864edf6ee66bb608317bd936b1b2/stations/station_coordinates_2026-11-23.csv) identifies Chamarajanagar, Karnataka. Its replacement coordinate is also unverified. The map therefore omits the pin and leaves the district unassigned. Chamarajanagar remains searchable and its readings remain downloadable.

The correction preserves the recorded station-level observations. City, Haryana, Karnataka and national daily aggregates were recalculated for affected dates across all available pollutants and years. Aggregation still gives each reporting city equal weight. Missing readings are excluded, never replaced with zero.

On 4 November 2024, the old Hisar PM2.5 average was 146.7 µg/m³; Hisar's own station recorded 273.0 µg/m³. The corrected Hisar value is 273.0. On 11 August 2024, only the Chamarajanagar monitor reported; Hisar now has no data. Chamarajanagar contributed to the old Hisar PM2.5 series on 365 days in 2024, including eight days without a Hisar reading.

Recalculated daily aggregates use the preserved station means at their published precision. The hour-of-day summaries for the affected cities, states and India are withheld until the historical hourly archive is reprocessed with the corrected assignment. A daily mean cannot reconstruct an hourly pattern. Other places' hourly summaries are unchanged.

[Machine-readable audit and station-file hashes](https://github.com/yashveeeeeeer/india-geodata/blob/main/data/air-quality/station-reassignment-audit.json) identify every affected date. [Reviewed station metadata](https://github.com/yashveeeeeeer/india-geodata/blob/main/data/air-quality/station-corrections.json) records the identity evidence. The [district environmental plan](https://cpcb.gov.in/uploads/DEP/Chamrajnagar-DEP.pdf#page=48) is a location reference, not verification of an exact monitoring coordinate.
