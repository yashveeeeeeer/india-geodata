# Global Multidimensional Poverty Index (OPHI)

The Oxford Poverty and Human Development Initiative (OPHI) publishes the [Global Multidimensional Poverty Index](https://ophi.org.uk/global-mpi/2025). India’s national MPI is a separate measure.

- The 2019–21 CSV contains India and 36 states and union territories. The maps show the 36 subnational rows.
- The trend table covers India and 29 comparable regions for 2005–06, 2015–16 and 2019–21. Use this table for changes over time. OPHI reports Andhra Pradesh at 0.029 in the 2019–21 snapshot and 0.028 in the trend series. The files preserve both values.
- `mpi` is a score between 0 and 1. `headcount_pct` is the percentage of people in multidimensional poverty. `intensity_pct` is their average share of weighted deprivations. The remaining percentage fields measure vulnerability and severe poverty.

OPHI supplies names without state codes. The 2019–21 join uses [LGD state boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/LGD_States.parquet) and two-digit `state_lgd` codes. Two union territory names required spelling or punctuation changes. The boundary reference date is unverified. The map field `geometry_repaired` flags repairs to Rajasthan, Madhya Pradesh and the Andaman and Nicobar Islands. The trend table retains OPHI’s geography without a polygon join.

[OPHI, University of Oxford](https://data.humdata.org/dataset/ind-mpi), via HDX (CC0). The [India Geodata state release](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/states) lists LGD boundaries as CC0.

## Rebuild

Extract `ophi-source.zip` into `source/` and add `LGD_States.parquet` from the link above. Run from the repository root with `requirements-constituency-data.txt` installed.

```sh
python scripts/build-global-mpi.py source out
```

All five indicators match both source tables. The LGD checksum matches the published state release. Both map formats contain 36 valid geometries with unique state codes.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/population-global-mpi/)
