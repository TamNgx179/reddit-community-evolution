# Community explorer handoff v1

Status: published and download-verified. All 16 uploaded assets match their local SHA-256 values. Use the [Community Atlas verified data v1 release](https://github.com/TamNgx179/reddit-community-evolution/releases/tag/community-explorer-data-v1). Exact URLs, byte counts and hashes are in [RELEASE_DOWNLOADS.json](RELEASE_DOWNLOADS.json).

## Expanded catalog

The default viewer now uses `artifacts/explorer/catalog-v2/catalog.json`, copied here as [catalog-v2.json](catalog-v2.json) for identification. It contains 12 independently verified archives, totaling 189,639,207 bytes. College admissions, Hockey and Political discussion each have 45 snapshots from January 2015 through September 2018. The year selector loads only one archive. Years 2015–2017 have 12 snapshots and 2018 has nine.

Use [CATALOG_SHA256SUMS.txt](CATALOG_SHA256SUMS.txt) to verify each archive. Keep the catalog and downloaded archives in the same directory and run `streamlit run apps/community_explorer.py -- --catalog PATH_TO_CATALOG`. All 12 archives have passed CRC, SHA-256 and semantic replay against their declared periods. They contain numerical graph evidence and aliases, not raw text or reviewer answers.

Download [catalog.json](https://github.com/TamNgx179/reddit-community-evolution/releases/download/community-explorer-data-v1/catalog.json), [CATALOG_SHA256SUMS.txt](https://github.com/TamNgx179/reddit-community-evolution/releases/download/community-explorer-data-v1/CATALOG_SHA256SUMS.txt) and the year ZIPs needed from the release into one directory. Small catalog metadata belongs in Git, large data archives are Release assets. The six-month archive below remains a compatible legacy export and is not the default catalog.

For fast first exploration, run `python scripts/warm_community_explorer.py --catalog PATH_TO_CATALOG` once after download verification. This generates a small local derived view cache. No extra shared service or raw-data modification is needed. The code automatically invalidates cached views after producer changes. See the run guide for cache limits and slow uncached paths.

The portable `community-explorer-verified.zip` is 23,220,025 bytes and contains both real cohorts for January–June 2016. SHA-256:

```text
e61890f76503a16917d5b1bd982989123767f7cadb74469df62c3205ef6d0b08
```

Use [SHA256SUMS.txt](SHA256SUMS.txt), [manifest.json](manifest.json) and [inventory.json](inventory.json) to identify this exact snapshot. Source manifests bind all 12 monthly graph/membership stages and both evaluation stages. The content-derived bundle ID is independent of ZIP creation time. Identical payloads can have different archive hashes if the timestamp changes.

The [legacy ZIP](https://github.com/TamNgx179/reddit-community-evolution/releases/download/community-explorer-data-v1/community-explorer-verified.zip) has also been downloaded and checked against the hash above. It is a Release asset rather than an ordinary tracked Git file. The small manifest, inventory and instructions belong in Git.

The local implementation and renderer sources belong to this handoff. Follow [the run guide](../../docs/COMMUNITY_EXPLORER.md). A recipient needs a checkout, optional UI environment and the ZIP. Original artifact paths on the exporter computer are not needed.

Thanh can extend the reference UI through the existing component/frame contract and finish report sections 4–6 and the abstract. The coordinator methods draft is [TECHNICAL_REPORT_DRAFT.md](../../reports/TECHNICAL_REPORT_DRAFT.md), covering sections 1–3, references and reproduction. It is a foundation for the group's final report, not a claim that the report is already complete. No team experiment, model score or label was changed by this delivery.
