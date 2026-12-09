# Community Atlas

An offline-capable, read-only viewer of frozen monthly Reddit reply networks. It connects a community's graph, archived temporal links and structural label without rerunning detection, tracking or training.

## Run

Use Python 3.13 on Windows for the recorded UI environment. Research environments remain separate. From the repository root:

```powershell
py -3.13 -m venv .venv-ui
.venv-ui/Scripts/python -m pip install -c configs/community_explorer_ui_constraints.txt ".[ui]"
Get-FileHash PATH_TO_ZIP -Algorithm SHA256
.venv-ui/Scripts/python -m streamlit run apps/community_explorer.py -- --bundle PATH_TO_ZIP
```

The Python package supports Python 3.11+. The constraints file records the tested Windows/Python 3.13 UI environment, rather than replacing any experiment lock. The compiled renderer is included in the Python wheel and repository. Node is only needed when changing the component's source.

Data and checksums are published in the [verified data release](https://github.com/TamNgx179/reddit-community-evolution/releases/tag/community-explorer-data-v1). All 16 assets were downloaded and hash-checked. Follow [the handoff](../handoffs/community-explorer-v1/README.md), placing catalog.json and the selected year ZIPs in one directory. Git clones contain code and small metadata, while the ZIPs are Release assets. The default catalog is `artifacts/explorer/catalog-v2/catalog.json`, loading one period at a time. Use `--catalog PATH_TO_CATALOG` for another directory, or `--bundle PATH_TO_ZIP` for the legacy single archive.

## Explore

1. Select a dataset and year. The verified catalog covers College admissions, Hockey and Political discussion from January 2015 through September 2018, 45 monthly snapshots per dataset. Dataset choices are sources, not the number of detected communities. A year contains up to 12 playable months. Switch years to inspect the next period.
2. In the overview, a node is a detected community. An edge sums reply weight between two detected groups. The canvas caption gives graph scope. Complete source counts, including separately counted observed users outside reply edges, are available under Settings → Data information.
3. Search or filter communities, then select one to open its archived lineage. A node now represents a cohort-scoped user alias and an edge represents a retained user reply connection. Branches come from archived tracking links, never equal local IDs. If no successor is accepted, the viewer separately shows original members still observed in that month's network and their actual induced replies. The banner explicitly distinguishes this member context from tracker continuity. If none remain, a true-zero state offers Return to selected month. No successor, label or edge is invented.
4. Step months, scrub or Play. Normal speed uses a 1.8-second transition and 1.1-second dwell. Slow uses 2.6 seconds, Fast uses 1.2 seconds, each with dwell. Gold highlights incoming display elements and coral highlights outgoing ones. Before/after counts remain visible. This interpolates presentation between observed snapshots, not a simulated observation or inferred social trajectory. Month-local community IDs are never matched to invent continuity. Pause stops timeline advancement while leaving camera interactions enabled. Arrow keys and Space work in the graph region. Reduced motion skips transitions, disables autoplay and keeps discrete stepping. The last month is the end of the selected period, not an invented dissolve label.
5. Open Details to read member retention, observed activity, internal edge retention, successors and directional inclusion. Close the drawer or press Escape to return to the canvas. An unresolved event remains unresolved. A dissolve label describes the operational observed-network rule, not proof of disappearance outside the corpus.
6. Open Settings to switch between 3D and 2D, set playback speed or enable reduced motion. The 2D mode provides the same data without WebGL and is also selected automatically if 3D fails. The searchable community list provides a keyboard alternative to graph clicks. Export current evidence downloads numerical evidence, references and display settings as JSON. Details and Settings are mutually exclusive.
7. Selecting a community shows a busy overlay and a Cancel button. Repeated clicks are coalesced and late responses cannot overwrite a newer selection. Prepared indexes and views are cached. First loading a large period still needs archive verification and may take several seconds.
8. In 2D, use +/− or the mouse wheel to zoom. Drag to pan. Fit and Reset restore the original scale and center. Zoom is bounded from 0.2× to 8×, and node picking uses the same transformed coordinates as rendering.
9. Hover a node to brighten its connected edges while unrelated lines recede. Line weight follows reply weight and background contrast adapts to density. In the overview, keyboard focus on a community button also traces its edges. All measured display edges remain present. No direction is implied for this undirected graph.

## Faster repeated loading

The host looks up bounded derived views before opening full graphs. Its disposable `.view-cache` sits beside the data catalog, contains JSON/gzip only and holds up to 48 views. Cache identity includes the authenticated source archive digest, cohort/selection and an automatic revision of the producer code. Corrupt or stale entries rebuild through the full reader. An unavailable cache still falls back to verified source loading. Keep raw archives for verification and uncached community requests.

Prime all dataset/year overviews and two common initial selections once:

```powershell
python scripts/warm_community_explorer.py --catalog artifacts/explorer/catalog-v2/catalog.json
```

The recorded catalog's 36 primed views total about 8 MiB. Other communities cache when opened. The raw graph cache stays limited to two periods. A stable frontend instance is reused across dataset/year switches, with old-scope responses discarded. Initial unprimed views or uncached selections after raw-cache eviction can still take several seconds. Restart the host after changing view-producing source. Layout and sample ranking use independent deterministic hash domains to prevent sampled nodes collapsing into a narrow sector.

Saved forecasts are explicitly unavailable in this historical catalog. Schema v1 refuses prediction rows rather than attaching a model from another time window. Forecast support requires a separately validated schema update.

The default view uses a warm neutral shell, slate canvas and muted teal controls. The community chooser and timeline stay visible. Advanced controls and source explanations are disclosed under Settings, and the evidence drawer is closed by default. There is no hero, snapshot badge or statistic-card grid.

## Display contract

| Layer | Meaning |
|---|---|
| Full key | Study reference, feature month, community ID, target month and target reference |
| Snapshot | Graph reference, graph ID, canonical membership reference, counts, alias memberships and weighted edges |
| Labels | The original six events, or null with unresolved/censored status and source reason |
| Links | All archived accepted branches and directional inclusion evidence |
| Display | At most 500 nodes and 2,000 edges, with full/display counts shown together |
| Layout | Fixed retrospective anchors with seed 42. Position is not social distance or a forecasting feature |

User samples are selected once from the lineage's union using a stable hash ranking. Display edges are induced on those users, ordered by descending weight and endpoint tie-break. The overview ranks communities by size, then ID. Full metrics and labels are not recomputed from the sample. New observed users are highlighted in amber and named in tooltips. Settings → New members only filters them explicitly. Absent display members have a count instead of fake edges.

Colors are inherited only along unambiguous one-to-one links. All community IDs remain month-local. Merges and splits can reset display colors. A new selection is fitted once for readability. Month changes retain user coordinates and the camera. Switching cohorts starts a separate component scope.

## Export from research artifacts

```powershell
python scripts/export_community_explorer.py --artifact-root PATH_TO_ARTIFACT_ROOT --config configs/community_explorer.toml --output NEW_DESTINATION.zip
```

The adapter reads only sealed source stages. The evaluation stage binds each month's completion-manifest hash. Before publication it checks the entire file inventory and hashes, graph protocol, canonical detector seed/resolution, membership reference, endpoints, unique edges, weights, counts, complete label keys, tracking branches and inclusion evidence. Empty-target/zero-score archived rows are validated as no-successor evidence rather than links.

Output is an inventory-bound ZIP containing `manifest.json` and one JSON per cohort. The manifest identifies schema, content-derived bundle ID, per-payload SHA-256, contexts and display policy. It includes no absolute source path. Received ZIPs undergo CRC, safe-path, case-collision, size, hash, key and semantic checks before display. Existing output paths are refused.

Only explicit numerical fields are exported. Raw post text, usernames, reverse alias mappings and reviewer answers are absent. The graph remains pseudonymized data. Alias replacement is not a claim of formal anonymity. Keep the original controlled source outside frontend assets.

## Development and verification

```powershell
python -m unittest tests.unit.test_visualization -v
cd src/reddit_sna/visualization/component/frontend
npm ci --ignore-scripts
npm run build
```

`bundle.py` owns source and archive validation, `frames.py` owns deterministic presentation, `component.py` registers local JS/CSS, and `apps/community_explorer.py` owns cohort/session selection. Only selection changes invoke Python. Already-loaded month playback stays in JavaScript. No REST service, database, live Reddit API, CDN or external font is required by the renderer. Streamlit usage telemetry is disabled in the recorded verification command.

The npm lock pins graph dependencies and build tooling. Runtime notices ship in `component/assets/THIRD_PARTY_NOTICES.txt`. Changes to source must rebuild `assets/explorer.js`. Keep node_modules and local environments out of product commits.

Browser acceptance uses visible role/label controls: select a dataset/year/community, change months, inspect an empty lineage frame, pause/seek, compare camera state, cancel a selection, clear an empty search, export evidence, enable Reduce motion and select 2D. Check wide and 390px viewports. Hardware WebGL context loss and operating-system reduced-motion toggles need separate device checks beyond the explicit 2D/reduced-motion controls.

Settings groups Display, Playback and Communities. Display selects 3D or 2D. New members only appears only in a community graph. Settings closes with Escape, its Close button or an outside click. The 3D renderer uses opaque, smoother spheres and a brighter categorical palette for legibility. Its initial camera centers on the current frame. Shadow-scoped hover tooltips do not participate in layout. Size, color and animation changes are presentation only.
