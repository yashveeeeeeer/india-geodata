# India Geodata

Geographic data for India, collected in one place for research, analysis, and mapping.

**[Browse datasets](https://yashveeeeeeer.github.io/india-geodata/) · [Downloads](https://github.com/yashveeeeeeer/india-geodata/releases) · [Tools and projects](https://yashveeeeeeer.github.io/india-geodata/projects/)**

## Get data

Start with the [dataset catalog](https://yashveeeeeeer.github.io/india-geodata/). Choose a dataset, read its coverage and source notes, and download the files you need.

The [LLM guide](https://yashveeeeeeer.github.io/india-geodata/llms.txt) lists datasets by use and links to a JSON record for each one. Check the observation period and boundary edition before choosing a file.

Small files are stored in the [data folders](https://github.com/yashveeeeeeer/india-geodata/tree/main/data). Larger files are available through GitHub Releases. Some datasets link to the original publisher.

With the GitHub CLI, you can download a specific file. For example, to get LGD state boundaries:

```bash
gh release download admin/states \
  --repo yashveeeeeeer/india-geodata \
  --pattern "LGD_States.parquet" \
  --dir downloads/states
```

### Frequently used guides

- [Census district boundaries and a code join](https://yashveeeeeeer.github.io/india-geodata/downloads/districts/)
- [Village polygons](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-villages/) and [tehsils, taluks and mandals](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-subdistricts/)
- [PIN code boundaries](https://yashveeeeeeer.github.io/india-geodata/datasets/postal-pincodes/) and [post office locations](https://yashveeeeeeer.github.io/india-geodata/datasets/postal-post-offices/)
- [Assembly constituencies](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-ac/) and [Lok Sabha constituencies](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-pc/)
- [State road Shapefiles](https://yashveeeeeeer.github.io/india-geodata/downloads/rural-roads/) and [PMGSY bulk downloads](https://yashveeeeeeer.github.io/india-geodata/downloads/pmgsy-roads/)
- [Nightlights by district and constituency](https://yashveeeeeeer.github.io/india-geodata/nightlights/)

## Available data

| Theme | Includes |
|---|---|
| Boundaries | States, districts, villages, constituencies, municipal wards, postal areas, police jurisdictions, and Survey of India reference maps |
| People and elections | Census data, population grids, election results, and linked socioeconomic datasets |
| Environment | Water, forests, land use, soil, floods, and air quality |
| Transport and buildings | Roads, railways, waterways, airports, and building footprints |
| Services and energy | Healthcare, education, and power facilities |
| Nighttime lights | Satellite observations summarized by district, assembly constituency, and parliamentary constituency |

Coverage, years, and formats vary by dataset. See the [catalog](https://yashveeeeeeer.github.io/india-geodata/) for individual downloads.

## Tools and projects

- **[Map Maker](https://yashveeeeeeer.github.io/india-geodata/maps/)**: Turn a spreadsheet into a map and export it.
- **[Electoral Data](https://yashveeeeeeer.github.io/india-geodata/electoral/)**: Find constituency boundary editions and election results.
- **[Nighttime Lights](https://yashveeeeeeer.github.io/india-geodata/nightlights/)**: Explore and download annual and monthly nightlights panels.
- **[Air Quality](https://yashveeeeeeer.github.io/india-geodata/projects/air-quality/)**: Explore monitoring-station readings and coverage.
- **[District to Constituency](https://yashveeeeeeer.github.io/india-geodata/projects/district-to-ac/)**: Estimate assembly constituency totals from district data using shared area.

## Using and citing the data

Before analysis, check the dataset’s dates, boundary edition, coordinate system, and known limitations. Boundaries from different sources or years may not match.

Each dataset’s documentation and metadata identify its sources and reuse terms. The repository’s [CC BY 4.0 license](https://github.com/yashveeeeeeer/india-geodata/blob/main/LICENSE) covers its documentation and original work; individual datasets retain their own licenses.

When publishing research, cite the original data sources and the version used, alongside [India Geodata](https://github.com/yashveeeeeeer/india-geodata/blob/main/CITATION.cff).

## Contribute

If you fix an error, fill a gap, or improve this collection, submit one focused pull request per improvement, including work done in another project. Include supporting sources and validation results.

If you find a problem without a verified fix, open an issue. When using an AI coding agent, include submitting the improvement in its task.

See the [contribution guide](https://github.com/yashveeeeeeer/india-geodata/blob/main/CONTRIBUTING.md) for the steps. This contribution expectation does not change any license terms.
