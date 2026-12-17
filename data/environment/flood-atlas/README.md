# India Flood Atlas

The Water and Climate Lab at IIT Gandhinagar provides 120 annual values
(1901-2020) for 711 district IDs and 34 state-level IDs. The risk tables use
742 district IDs, 40 state-level IDs and 80 sub-basin IDs. Check the IDs before
joining tables. The sub-basin file contains risk indicators only.

## Contents

| File | Description | Size |
|---|---|---|
| `District_Wise_annual_flood_area.json` | Annual flooded area per district (1901–2020) | 1.6 MB |
| `District_Wise_annual_flood_frac.json` | Annual flood fraction per district | 1.5 MB |
| `District_Wise_flood_risk_data.json` | District-level flood risk metrics | 90 KB |
| `District_Wise_max_flood_area_frac.json` | Maximum flood area fraction per district | 49 KB |
| `State_Wise_annual_flood_area.json` | Annual flooded area per state | 81 KB |
| `State_Wise_annual_flood_frac.json` | Annual flood fraction per state | 72 KB |
| `State_Wise_flood_risk_data.json` | State-level flood risk metrics | 5 KB |
| `State_Wise_max_flood_area_frac.json` | Maximum flood area fraction per state | 2 KB |
| `Subbasin_Wise_flood_risk_data.json` | Sub-basin flood risk metrics | 9 KB |

## Methodology

Flood areas were reconstructed using the combined H08-CaMa-Flood hydrological
and hydrodynamic model at 10 km spatial resolution. The role of 51 major
reservoirs was considered in the flood risk assessment.

## Source

- **Dashboard:** <https://indiafloodatlas.in/>
- **Repository:** <https://github.com/wcl-iitgn/india-flood-atlas-data>

## Citation

Vegad, U., Pokhrel, Y., and Mishra, V.: Flood risk assessment for Indian
sub-continental river basins, *Hydrology and Earth System Sciences*, 28,
1107–1126, 2024. <https://doi.org/10.5194/hess-28-1107-2024>

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-flood-atlas/)
