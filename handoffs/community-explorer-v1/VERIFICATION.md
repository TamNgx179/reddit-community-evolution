# Executed verification

Verified on Windows/Python 3.13 with Streamlit 1.51.0, 3d-force-graph 1.80.3 and esbuild 0.25.12. This record describes the final delivered viewer.

| Check | Outcome |
|---|---|
| Python regression | 62 tests passed, including real-file archive, lineage, context, cache and host cases |
| Frontend | 9 JavaScript tests passed and local bundle built |
| Installed wheel | 24 file-backed visualization/cache tests passed in a separate environment |
| Portable data | 12 period archives, 3 source cohorts, 135 monthly snapshots |
| Source periods | January 2015 through September 2018, 45 snapshots per cohort |
| Period archive total | 189,639,207 bytes, each below 50 MiB |
| Legacy archive | Two cohorts, January–June 2016, 23,220,025 bytes |
| Browser | Dataset/year pointer selection, community loading/cancel, playback, exclusive panels, 3D/2D, zoom/pan and edge focus verified |
| Responsive | 1440×1000 and 390×844 at normal zoom inspected |
| Presentation timing | Normal transition about 1.8 seconds, reduced-motion stepping without animation |
| Cached loading | Authenticated header plus cached view about 0.03–0.11 seconds for all 12 periods on the test machine |
| Live host samples | Server preparation about 87–134 ms and cached community selection about 0.33 seconds |

Performance samples do not include every possible network/device condition. Uncached selections after raw-cache eviction can still need several seconds. The bounded JSON/gzip view cache is disposable and rebuilds through the full verified source reader. The viewer retains one frontend instance across dataset/year switches, while raw graph memory is limited to two periods.

The sampled layout uses an independent deterministic hash from sample ranking, preventing a narrow-sector sampling artifact. Edge focus changes presentation only and preserves source connections, weights, labels and forecasting scores. Original-member context is explicitly distinguished from accepted tracker continuity. A true-zero observation does not receive invented nodes.

## Re-run

```powershell
python -m unittest tests.unit.test_visualization tests.unit.test_visualization_runtime tests.unit.test_visualization_host tests.unit.test_artifacts tests.unit.test_archive tests.unit.test_jaccard_tracking tests.unit.test_detection_summary tests.unit.test_graph_export tests.integration.test_graph_reader -v
npm --prefix src/reddit_sna/visualization/component/frontend test
npm --prefix src/reddit_sna/visualization/component/frontend run build
```

The optional host test requires the UI extra. Use [the run guide](../../docs/COMMUNITY_EXPLORER.md) to install the UI environment and repeat the browser checks. Published asset checksums and download verification are recorded in RELEASE_DOWNLOADS.json.

No scientific label, prediction, evaluation score or source artifact was changed by this presentation delivery. Saved forecasts are not loaded in this viewer. Hardware context loss, sustained hover/GPU profiling and touch-pinch testing were not separately certified.
