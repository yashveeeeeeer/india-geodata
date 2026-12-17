# Uttar Pradesh: DBN Mobile Tower Project

Snapshot as of **30 September 2026**, checked 12 December 2026. Digital Bharat Nidhi, Department of Telecommunications, reports **270 commissioned towers** and **365 villages covered** across 25 listed districts. These figures describe one programme. They do not measure total mobile coverage, signal quality, population coverage or all operators' infrastructure.

Sources: [commissioned towers](https://dbn.gov.in/dashboard/mobile-tower-commissioned/uttar-pradesh) and [villages covered](https://dbn.gov.in/dashboard/mobile-tower-village-covered/uttar-pradesh). Reproduced under the [DBN copyright policy](https://dbn.gov.in/policies/copyright-policy), which permits accurate reproduction with prominent acknowledgement. This is not a claim that the source uses a Creative Commons license.

The CSV joins all 25 published district names to the portal district layer (`docs/maps/data/districts.topo.json`) by reviewed name matching and includes its 75 Uttar Pradesh district LGD identifiers. Source spellings are retained. Three spelling aliases are explicit: Mahrajganj to Maharajganj, Shrawasti to Shravasti, and Siddharthnagar to Siddharth Nagar. The join establishes identity, not the reference date of district geometry. No new boundaries are supplied.

`reporting_status=reported` means a district appears in both source tables. `not_listed` means it is absent from those tables: both counts and the source name are blank, **not zero**. Do not infer that these 50 districts have no towers or no mobile service. The snapshot is fixed to its stated date; future updates should be separate snapshots.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/up-dbn-2026-09-30/)
