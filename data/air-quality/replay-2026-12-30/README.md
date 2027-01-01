# Archive replay through 30 December 2026

This check covers the 52 [aq-live](https://github.com/yashveeeeeeer/india-geodata/releases/tag/aq-live) files in [assets.csv](assets.csv), as retrieved on 1 January 2027. The timestamps in the register describe release assets. Observation dates come from the readings. The inputs contain gaps. The last available file ends partway through 30 December. There is no imputation, extrapolation to a full day or claim of continuous coverage.

The archive holds 3,355,221 rows. The six displayed pollutants use the project's existing inverse sub-index curves for each reading before averaging. For those pollutants, 557,118 rows with a value and timestamp could not be assigned uniquely to a registry ID. They stay in the source. Seven normalized registry names identify multiple IDs. Six occur among the eligible observations. The previous choice of the last registry entry affected 1,715 monitor, pollutant and day combinations. Removing that assumption leaves 131,005 values across 467 monitors. The national and state means give each contributing city equal weight. Counts describe contributing monitors.

New CPCB snapshots retain the source `siteId` in the nullable `site_id` field. The live map can still show city readings that lack a registry match. A supplied ID outside the registry cannot be attached to another monitor by name. Older archives lack site IDs. For them, use a unique normalized name or unique operator-free name, and leave unresolved identities unassigned. Do not backfill an earlier observation from a later station listing. Avoid mixing a legacy snapshot and an identified snapshot for the same site label at the same time. The append step stops on that overlap.

## Reproduce

In a separate checkout with the original data at `5a7ba0ca50223ae1b8fc92aefb3e44e57ada20a8` and the reviewed scripts, place the pinned files alone in `.aq-archive/`. Keep the original source bytes. A release asset can change under the same name. Check its digest before replaying.

```sh
python scripts/rebuild-aq-from-archive.py --archive-dir .aq-archive
python scripts/verify_aq_replay.py .aq-archive
```

The second command checks input hashes and duplicate keys, evaluates the same published scale with NumPy interpolation and compares the matrices, city, state and national values by ID and date. It checks monitor counts and rounding to 0.01 for CO and 0.1 for the other pollutants. This fixed snapshot has 76,360 aggregate values. Subsequent live data requires a new comparison window. For deployment checks see [operations](../operations.md).
