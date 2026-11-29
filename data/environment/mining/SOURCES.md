# Official mining layers: source assessment

Checked on 29 November 2026. The [public PM GatiShakti portal](https://ugi.pmgatishakti.gov.in/) returned HTTP 403 in this review. Its live mining layer, schema, current geometry coverage, update date, download facility and redistribution terms could not be inspected. This is an access limitation of this review, not a claim that authorized users cannot use the portal.

## What official publications establish

- The [Ministry of Mines release of 16 August 2022](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1852286&lang=2&reg=48) describes IBM's work with BISAG-N on two layers: mineral concessions (existing leases and auction-granted composite licences) and successfully auctioned blocks awaiting lease execution. It reports approximately 3,154 working and non-working leases/auctioned blocks over 297,200 hectares, then under validation. These are historical figures, not a current layer inventory. They do not describe only operational mine footprints.
- A [2026 Madhya Pradesh presentation hosted by the Ministry of Mines](https://mines.gov.in/admin/storage/ckeditor/03_1767944676.pdf#page=6), PDF page 6 (printed slide 5), shows **Major Mineral Concession leases / Mining Leases** and **Auctioned/Reserved Mineral Blocks**. The latter includes **Auctioned Mining Leases (Where Lease Deed Not Executed)**; the following composite-licence label is partly cut off. The state screenshot separately shows lease, buffer and mining-asset categories. These are observed labels from a State Master Plan screenshot, not verified names or availability in the live public UGI portal. The presentation depicts block/lease areas; it does not provide a downloadable geometry schema or establish the precise public layer a particular user has seen.
- The [5 December 2025 Rajya Sabha answer, question 702](https://sansad.in/getFile/annex/269/AU702_kJOGjz.pdf?source=pqars) describes public access through self-registration and two-factor authentication, with query-based analytical reports from selected layers. Access to reports does not establish a public bulk GIS export or permission to redistribute underlying geometry.

## IBM public alternatives checked

| Source | What is established | Remaining limitation |
| --- | --- | --- |
| [Mineral Economics Division](https://ibm.gov.in/IBMPortal/pages/Mineral_Economics), mining lease directory | Lease location, area, lessee and grant/execution/term information; page describes paid hard-copy access | No verified public national vector download or open redistribution terms |
| [Mining lease distribution, 31 March 2023 (provisional)](https://ibm.gov.in/writereaddata/files/17149918876638b30f3dcd104_Tables_ML_Data_.pdf) | Actual four-page PDF inspected: 3,007 leases and 282,356.54 hectares, summarized by state, area class, sector and mineral; excludes atomic, hydrocarbon energy and minor minerals | Statistical tables, without feature geometries; this is not the requested GIS layer |
| [Mineral Map Cell](https://www.ibm.gov.in/IBMPortal/pages/MINERAL_MAP_CELL_) | Multi Mineral Leasehold maps at 1:50,000; major-mineral leases excluding coal, atomic and minor minerals; page describes hard-copy map sales | Published map descriptions are not national downloadable GIS or an open data license; historical sheet dates vary |
| [Mining Tenement System](https://www.ibm.gov.in/IBMPortal/pages/MINING_TENEMENT_SYSTEM_PROJECT) | Operational systems covering concession-related administration | System/module availability does not establish an openly downloadable national lease layer |

Mineral resources, deposits and occurrences are separate evidence of geology. They cannot be substituted for a mine's operating footprint or a concession boundary. No occurrence data is represented as a mines layer here.

## Published alternative and unresolved scope

The [India Maus v2 selection](README.md) is an openly licensed, imagery-based 2019 mining land footprint product. It is a separate product from the government concessions and auction-block layers. The full upstream file and actual India records were downloaded and validated; the public data license is CC BY-SA 4.0.

The exact GatiShakti request remains unresolved and is tracked in [issue #85](https://github.com/yashveeeeeeer/india-geodata/issues/85). Completing it needs the specific layer label/publisher and its dated schema/coverage from authorized access, an actual permitted export, and source-specific terms allowing public hosting. No sign-in was bypassed, authenticated endpoint guessed, or provider contacted. No exact-layer geometry is published without that evidence.
