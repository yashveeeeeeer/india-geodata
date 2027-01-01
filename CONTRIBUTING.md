# Contributing to India Geodata

Thanks for your interest in improving this dataset collection.

## Contribute improvements back

If you fix an error, fill a gap, or improve the data, metadata, documentation, or scripts, submit one focused pull request (PR) per improvement to [India Geodata](https://github.com/yashveeeeeeer/india-geodata). This expectation also applies to improvements made while using the data in another project.

Check existing issues and PRs first. Include the affected files or datasets, supporting sources, and validation results. Push your changes to your own fork and open the PR against this repository.

If you find a problem but do not have a verified fix, [open an issue](https://github.com/yashveeeeeeer/india-geodata/issues/new?template=data_correction.md) with enough detail to investigate it.

If you use an AI coding agent, include submitting the improvement in its task. It should submit the PR when authorized and able. Otherwise, it should provide a ready-to-submit patch, a PR description, and the reason it could not submit.

This is a contribution expectation, not an additional license condition. All existing licenses remain unchanged.

## Ways to contribute

- **Report data errors** -- Incorrect boundaries, misattributed features, outdated information
- **Suggest new datasets** -- Open-licensed Indian geospatial data we should include
- **Improve documentation** -- Fix typos, add attribute descriptions, clarify source notes
- **Add metadata** -- Help fill in `metadata.json` files with attribute tables and coverage details

## Reporting data issues

Use the [Data correction](../../issues/new?template=data_correction.md) issue template. Please include:

1. Which dataset contains the error (path or release tag)
2. The specific feature or geographic area affected
3. What the correct data should be
4. A source reference (government gazette, official notification, etc.) if available

## Suggesting a new dataset

Search [existing requests](https://github.com/yashveeeeeeer/india-geodata/issues?q=is%3Aissue) and [pull requests](https://github.com/yashveeeeeeer/india-geodata/pulls) first. If the dataset is missing, use the [dataset request](https://github.com/yashveeeeeeer/india-geodata/issues/new?template=data_request.md) template. Explain what your project needs and where the closest dataset falls short. Include the area, period, format and any known source or license details. Keep private information out of public issues.

Requirements for inclusion:
- Must be openly licensed (CC0, CC BY, OGL, or equivalent)
- Must cover Indian geography
- Must be from a verifiable source (government, academic, or established community project)

## Adding data via pull request

1. Fork the repository
2. Add data files under the appropriate `data/{category}/{level}/` directory
3. Create a `metadata.json` following the schema used by existing datasets
4. Create or update the directory `README.md`
5. Run `python scripts/validate-metadata.py` to check your metadata
6. Update the catalogue and LLM guide as described below
7. Submit a pull request with a clear description of the dataset

### Dataset discovery

Add one line under the relevant subject in [`docs/llms.txt`](docs/llms.txt) in the same PR as the dataset. Use the exact `name` from `metadata.json` for the filename. Write a short label that distinguishes the dataset from similar options.

```markdown
- [District polygons for Census years and other administrative editions](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-districts.json)
```

Update the label when the recommended use changes. Replace links for renamed datasets and remove links for deleted datasets. Mark earlier editions that remain available for replication. Document the period or its uncertainty in `coverage.temporal`. Keep source terms, file details and limitations in the dataset record.

Install PyYAML and run `python scripts/generate-catalog.py` with an authenticated GitHub CLI to refresh the catalogue. Review the catalogue diff for missing release assets before committing. Run `python scripts/llm_guide.py` to check coverage offline. The site build generates the JSON records from the catalogue and source metadata. Do not commit generated JSON records.

### Air quality updates

The hourly publisher and the daily and historical rebuilds also require **LLM guide coverage**. They push a candidate to a temporary `aq-check/` branch and wait for the same guide workflow to pass on that commit. A concurrent change to `main` requires a rebase and a new check. Only air quality outputs can use this publishing path.

Local and hosted publishers both need a real push event. A hosted run uses the repository secret `AQ_CHECK_PUSH_TOKEN` only to create the temporary branch. Use a dedicated, expiring credential scoped to this repository with Contents write access and no bypass privileges. The checkout token still makes the ordinary fast-forward to `main`. Provisioning or rotating the secret requires maintainer approval. See the [publication and recovery checks](data/air-quality/operations.md) before enabling this path.

## Dataset pages and search

Keep the dataset ID and existing download paths stable. Use a standalone guide for a dataset that already has one. A shared selector with a fragment remains a guide link, with a separate dataset page for the record. Add concise selection advice, local names and verified file choices in `docs/_data/dataset_notes.yml`. Cite original authors and source terms. Do not infer a date or creator from a hosting service.

After generating the catalogue, run `python scripts/llm_guide.py --output docs/datasets`, `python scripts/dataset_pages.py`, `python scripts/district_preview.py` and `python scripts/asset_versions.py` before Jekyll. The preview uses pyshp 2.3.1. Generated HTML, JS file lists and previews stay out of Git. Use the Test catalogue pages workflow for the exact dependencies and build order.

Run `python scripts/check-catalog-downloads.py _site/index.html` after Jekyll to trim indentation, finalize sitemap membership and verify the HTML and downloads. Then run `python scripts/llm_guide.py --check-site _site` and `python tests/check_catalog_browser.py _site`. The browser test uses local files only. Include the preferred HTML link in each new dataset README and release description.

On a production deployment, the build compares page content with the last published search-state.json. Only changed pages get new sitemap dates. After a successful deployment the workflow sends changed URLs to IndexNow. Pull requests never send notifications.

## Style guide

- Directory names: lowercase, hyphen-separated (`census-2011`, `rural-roads`)
- Preserve original filenames from source data
- One `metadata.json` and one `README.md` per leaf data directory
- All coordinates in WGS 84 (EPSG:4326) unless noted
- Keep commit messages descriptive and concise

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). Be respectful and constructive.
