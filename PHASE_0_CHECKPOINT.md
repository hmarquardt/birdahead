# BirdAhead Thermal Habitat Observatory — Phase 0 checkpoint

**Saved 2026-12-05 on `feat/thermal-habitat-observatory`, based on `aa53bc0`.** This is a local research handoff. The scope was reduced after acquisition, processing, figure generation and one independent download-and-replay. The production Worker, D1, R2, PWA entry point, workflows and deployment settings received no changes. No merge, deployment or paid resource was requested or performed.

## Limited closeout following b152554

### 1. Dashboard verified

**Observed experiment, 2026-12-06 UTC.** Served the standalone Vite build over loopback. Chrome 158.0.8127.108 selected the latest accepted overpass by default. All 60 selections matched their observation receipts for west, east and control medians, Celsius units, UTC date/time, age, and source URL. Eleven maps decoded and matched the committed PNG checksums. All 49 rejected selections removed the previous map and showed an unavailable difference. The history and calendar images decoded, and the native footprint and uncertainty disclosures were present.

Before repair, the selector expanded the page to 402 px at both 390 and 320 px widths. The readings card could scroll the date completely offscreen, and leaving the tab open across a simulated day kept the old age. The selector now fits its column, the card repeats the historical UTC overpass time, and the age refreshes while open and when visibility changes. The repeat browser run passed at 1280, 768, 390 and 320 px, on accepted and rejected views, with no page exceptions. These are browser viewport checks, not physical-device tests.

Reproduce from the repository root with the existing app dependencies and local Chrome:

```sh
app/node_modules/.bin/vite build app/research/thermal --base ./ --outDir ../../../experiments/private/thermal/dashboard
uv run --locked --with playwright python -m tooling.thermal.verify_dashboard
```

### 2. Why the original 49 scenes were rejected

**Observed experiment.** Read the saved decisions and the existing baseline Gibson QA bitfields. The diagnostic checked both core cell counts against each original receipt. No temperature window was fetched or recomputed. Each scene appears once in the following breakdown. The additional mask-bit counts below it can overlap. [Per-scene and per-core evidence](experiments/thermal/rejection-diagnostics.csv) · [Offline diagnostic](tooling/thermal/rejections.py).

| Final recorded decision and diagnostic | Scenes |
|---|---:|
| Cloud-obscured. Both cores had ≥90% direct cloud/shadow/cirrus flags. | 15 |
| Insufficient valid water. Cloud/shadow/cirrus or the 1 km cloud-distance exclusion alone removed enough cells to fail at least one core. | 21 |
| Insufficient valid water. Cloud/proximity flags alone left enough cells in both cores, but the ST_QA screen alone removed enough to fail at least one. | 13 |
| Missing thermal product / unavailable mirror asset / final processing error among these 49 | 0 / 0 / 0 |
| **Total** | **49** |

The formal coverage failures involved both cores on 41 dates, west only on seven, and east only on one. Across all 49, the uncertainty exclusion (ST_QA missing or >3 K) by itself affected more than 40% of at least one core on **49** dates. The corresponding counts for direct cloud, cloud proximity, missing water flag and freeze/snow were **22, 36, 22 and 6**. Fill, saturation and emissivity/high-temperature flags individually crossed that threshold on zero dates. ST_QA includes cloud-distance information. These are overlapping screening diagnostics; the bitfield cannot establish a unique atmospheric cause or distinguish every cause within a combined bit.

**Interpretation of 18.3%.** The denominator is 60 processed scenes. The deliberately clearer historical subset passed on 4/14 dates (28.6%), the complete *eligible mirrored Tier 1* 2025 cohort on 6/34 (17.6%), and the consecutive recent eligible subset on 1/12 (8.3%). This is a measured sample yield. It cannot estimate archive-wide usability without measuring the unselected scenes and addressing mirror, tier and seasonal selection. Of 405 catalog opportunities, 44 had no standard thermal product. Of the 361 with thermal products, 16 lacked a corresponding mirror item at inventory time, 345 had one and 280 met the Tier 1/full-core candidate rules. Those availability filters precede scientific rejection. They can change which dates are tested; the direction and size of that bias are unknown. No threshold or validated observation changed.

To regenerate just this diagnostic, run `uv run --locked python -m tooling.thermal.rejections`.

### 3. Later imagery access

**Observed experiment, 2026-12-06 UTC.** Exact-product lookups only. Both are real Tier 1 Collection 2 Level 2 surface-temperature products. Neither yielded the required thermal and QA rasters through the authorized access paths available in this checkout. No new scene decision or temperature was recorded. [Timestamped product IDs, endpoints and HTTP evidence](experiments/thermal/recent-pair-access.json).

| Acquisition | USGS product ID | USGS and Earth Search catalog result | Local quality decision |
|---|---|---|---|
| 2026-10-11 | `LC09_L2SP_022033_20261011_20261012_02_T1` | Both listed the product and thermal assets | Unmeasured |
| 2026-11-20 | `LC08_L2SP_022033_20261120_20261201_02_T1` | Both listed the product and thermal assets | Unmeasured |

For each product, Planetary Computer returned 404 for the item and a successful public-token Azure prefix listing returned zero objects across matching processing revisions. At LandsatLook, a range request for ST_B10 returned HTTP 200 HTML at the EROS login host. Earth Search listed all six required science/QA layers and MTL, but its data links pointed to the USGS requester-pays S3 bucket. Anonymous range requests returned 403. Google Earth Engine returned 401 on the individual asset lookups. Google's Collection 2 storage bucket returned 400 explicitly requiring a requester-pays project. No configured USGS or Earth Engine credentials were found for this use. No billing project or requester-pays option was used. This establishes an access blocker for the tested paths. Catalog metadata alone cannot determine water quality. [USGS cloud access terms](https://www.usgs.gov/landsat-missions/landsat-commercial-cloud-data-access) · [Google Collection 2 access](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2) · [Earth Engine access requirements](https://developers.google.com/earth-engine/guides/access).

**Closeout result.** August 24, 2026 remains the latest confirmed usable observation, with a west-minus-east difference of +3.55 °C. Its absolute local accuracy still lacks independent field calibration. The three objectives used existing observations and thresholds. The 102 Python tests, 28 app tests and standalone browser verification passed. Both Vite builds succeeded; the existing production app build emitted its two previously recorded CSS warnings. The feature branch is the delivery boundary.

## Original single-map handoff

**Smallest remaining task to produce a map: none.** The artifact below is defensible as a quality-screened, single-overpass estimate of **open-water skin temperature in two predefined sampling cores**. The published geographic outline includes unsampled water south of the dike tip. Gray areas have no displayed measurement. Independent calibration of local absolute temperature, circulation direction and industrial heat output remains open.

- [August 24 thermal map](experiments/thermal/figures/LC09_L2SP_022033_20260824_20260825_02_T1.png) · [georeferenced Celsius raster](experiments/thermal/observations/LC09_L2SP_022033_20260824_20260825_02_T1/Gibson-temperature.tif) · [QA bitfield](experiments/thermal/observations/LC09_L2SP_022033_20260824_20260825_02_T1/Gibson-quality.tif) · [source, statistics, recipe and checksums](experiments/thermal/observations/LC09_L2SP_022033_20260824_20260825_02_T1/observation.json).
- Landsat 9, WRS-2 022/033, Collection 02 L2SP Tier 1. Acquisition **2026-08-24 16:29:33 UTC**. USGS generated this product on August 25 at 11:42 UTC using LPGS 16.6.0 and surface-temperature algorithm 1.5.0. First public availability is unknown. The measurement was **103 days old** at the checkpoint.
- Western median **31.51 °C / 88.72 °F**, eastern median **27.96 °C / 82.33 °F**, west minus east **+3.55 °C**. Valid areas were 3.818 km² (100%) and 2.341 km² (94.2%). West and east median ST_QA were 1.86 and 1.91 K. All nine shoreline/cloud-distance combinations passed and gave differences from +3.23 to +3.65 °C. The Dogwood control failed coverage on this overpass. Its temperature is unavailable.
- A fresh retrieval of this exact product into temporary storage reproduced both source-window checksums, four GeoTIFF hashes, the zonal statistics and the sensitivity results. A separate offline check matched all 14 PNG hashes. The map PNG SHA-256 is `aacc6d89e174214c958c477182406149abcbf0d4d5772a1e9c2c3648087ed632`. Reproduction confirms implementation and lineage. An independent field measurement would be needed to quantify site-specific temperature bias.

For a handoff requiring a single verified map, open the PNG and its receipt, run the offline check under **Reproduction** below, and deliver those existing files with the date, units, coverage and uncertainty. No new satellite search is needed.

## Completed work and measured results

| Question | Observed experiment |
|---|---|
| Which acquisitions exist? | From 2016-01-01 to the 2026-12-05 20:30 UTC cutoff, the two catalogs returned 1,101 retained records: 400 USGS Level 1, 356 USGS Level 2 ST and 345 Planetary Computer Level 2. Deduplicating by satellite, UTC acquisition date, WRS path and row gives **405 scene opportunities**, **361 with a daytime thermal product**. Of those, 340 appeared in both thermal catalogs. The other 44 opportunities have no cataloged standard ST. |
| How often? | The median interval between thermal dates was 16 days in 2016–2020, with two 32-day gaps. All 224 intervals between the 225 thermal dates from 2022 to cutoff were eight days. Across the entire window the meteorological-season totals were winter 86, spring 92, summer 92, autumn 91. December 2026 is partial. |
| How often did measurements pass? | **60 unique Gibson scenes processed, 11 accepted, 49 rejected**. Fifteen rejections had at least 90% cloud/shadow/cirrus-flagged cells in both cores. The other 34 failed the water coverage/area gates. Final processing failures: zero. Replays and control windows do not add scene counts. The twelve most recent eligible mirrored scenes yielded one accepted pair. In 2025 six of all 34 eligible mirrored Tier 1 scenes passed, with 168 days between the March 22 and September 6 acceptances. |
| Does scene cloud cover predict yield? | Only nine of 31 processed scenes with scene-wide cloud ≤20% passed both cores, and two accepted scenes lay outside that group. Within the full thermal catalog 132 of 361 were at or below 20%. The remaining archive has no measured usability classification. |
| Is there a thermal gradient? | On all 11 accepted dates west was warmer, by **+0.75 to +3.55 °C**, median **+1.73 °C**. Each passed all nine mask variants with positive difference. Five winter dates had a median difference of +1.33 °C and three summer dates +2.74 °C. One spring and two autumn dates passed. The sample combines seasonal low-cloud selections, a full eligible 2025 cohort, and recent scenes. These results support a repeated spatial pattern under screened conditions. Seasonal effects and year-round persistence remain unverified. |
| What challenges that interpretation? | Ten of eleven differences were smaller than the root-sum-square of the two median pixel ST_QA values. None exceeded their sum. These comparisons show error scale only. Cross-basin error covariance is unknown and no basin confidence interval was estimated. Spatially correlated atmosphere, emissivity, mask selection, wind, ice, depth and time of day remain possible contributors. The median encoded emissivity was 0.988 in both cores on every accepted date. This cannot independently establish the true emissivity. |
| Other opportunities? | NASA CMR returned 2,179 ECOSTRESS V2 swath granules intersecting the study point, representing 1,609 orbits including 801 night orbits. The V2 tile search returned 1,935 granules (1,287 orbits, 615 night) and V3 returned 516 (302 orbits, 126 night). Versions, tiles and adjacent granules overlap. These are footprint opportunities. ECOSTRESS water pixels and local cloud quality were not processed. |
| How fresh are products? | Across processed observations acquired since 2025, the median acquisition-to-USGS-generation lag from MTL was 8.0 days for L8 (26 products) and 1.3 days for L9 (20 products). Reprocessing can inflate catalog-created lags substantially. No historical first-seen series exists. Daily discovery, processing per new product, and dated updates only after acceptance fit these results. A daily temperature reporting promise would be unsupported. |

The August map is the **latest confirmed usable observation in the accessible sample**. USGS also lists October 11 and November 20, 2026 products absent from the processing mirror during this run. The USGS anonymous asset request returned an EROS login page, and Earth Search references requester-pays storage. Their local water quality remains unknown, including the November 20 scene with 0.09% scene-wide cloud. The newest scene actually processed, November 28, was cloud-obscured.

## Method and geographic decisions

**Verified documentation and observed geometry.** The NHD `Broad Pond` feature, permanent ID 155855808, covers 11.90 km² at the station. The area and long indentation agree with the Indiana field study describing the 1,180 ha impoundment and a central dike separating discharge and intake. The versioned GeoJSON includes the reservoir, approximate station reference point, traced central dike, both sampling cores, candidate reference lakes and the USFWS Cane Ridge managed tract. The latter includes land. Exact intake/discharge coordinates, present flow direction and residence time were not verified. No thermal measurements were used to draw the east/west divider. [Source registry](docs/thermal/SOURCE_REGISTRY.md) · [Sampling GeoJSON](experiments/thermal/sampling-v1.geojson).

**Observed processing.** The processor reads six aligned COG windows per site, checks STAC scaling and Level 2 MTL identity/calibration, and converts nonfill ST_B10 DN to Celsius with `DN × 0.00341802 + 149 − 273.15`. Fahrenheit is computed from Celsius. Distances and areas use WGS 84 / UTM 16N (EPSG:32616). The baseline retains native-grid centers in a 150 m eroded core, including a buffer along the dike. The area south of its mapped tip is excluded from the paired comparison.

The quality mask requires QA_PIXEL water, screens fill, dilated cloud, cirrus, cloud, shadow, snow/ice, and medium-or-higher/reserved confidence flags; any QA_RADSAT flag rejects a cell. Further rules require ST_QA ≤3 K, cloud distance ≥1 km, emissivity 0.97–1.00 and temperature >1 to ≤45 °C. Near-freezing liquid water can be lost. Missing ST or emissivity yields no valid estimate. Each core requires ≥60% valid area and ≥0.10 km². Experimental sensitivity crosses 90/150/180 m shoreline exclusions with 0.5/1/2 km cloud exclusions. These screening choices are provisional. The 30 m grid is resampled from roughly 100 m thermal resolution. Area divided by 10,000 m² is a footprint-equivalent count, with no assumption of independent samples.

Mask bits 0–8 respectively denote fill, cloud/shadow/cirrus, freeze/snow, missing water flag, radiometric saturation/terrain QA, ST uncertainty, cloud distance, emissivity/high temperature, and outside sampling core. Zero denotes retained water. Temperature nodata is −9999. Per-core receipts include min/max, percentiles, IQR, area, valid and rejected fractions, median and p95 ST_QA, and support. Insufficient coverage suppresses the summary median. Some individually valid pixels remain in rejected-scene diagnostic crops.

**Control-site decisions.** Hovey, 61 km away, is large enough but outside every daytime Gibson thermal footprint in this search. Dogwood Lake, 66 km away, has 0.83 km² of 150 m core in the same scenes. Indiana DNR documents its fishery and recreation use. We used it as a candidate regional reference; contemporary heat inputs and meteorological equivalence need independent confirmation. Dogwood passed on 23 processed dates, seven coincident with accepted Gibson pairs. Cane Ridge has managed shallow water and a documented historical water-supply connection to Gibson. Snakey Point has extensive emergent vegetation. Sugar Ridge comprises many small pits. All three are weak open-water controls. The screened upstream Wabash polygon retains only about 1,145 m² at 150 m erosion and zero at 180 m. [Wabash screening reach](experiments/thermal/wabash-screen-v1.geojson).

## Data and code handoff

| Path | Contents |
|---|---|
| [Source registry](docs/thermal/SOURCE_REGISTRY.md) | Dated primary sources, access methods, licensing and limitations for Landsat, ECOSTRESS, SLSTR, MODIS, VIIRS, LakeTEMP, NOAA, EIA, hydrography and operating plans. |
| [Inventory](experiments/thermal/landsat.csv) · [deduplicated opportunities](experiments/thermal/opportunities.csv) · [months](experiments/thermal/months.csv) · [summary](experiments/thermal/inventory-summary.json) · [ECOSTRESS](experiments/thermal/ecostress.csv) | Scene and product IDs, catalog URLs, dates, WRS, assets, footprint coverage, counts, intervals, versions and orbit/illumination evidence. Dates encoded in USGS product identifiers describe that processing revision. |
| [Measurements](experiments/thermal/measurements.csv) · [observations](experiments/thermal/observations/) | All 60 decisions with per-product receipts and cropped Gibson and Dogwood temperature and quality GeoTIFFs. The 240 TIFFs together occupy 886,876 bytes. The repository contains no full satellite scenes. |
| [Seasonal comparison](experiments/thermal/figures/winter-summer.png) · [calendar](experiments/thermal/figures/calendar.png) · [gradient chart](experiments/thermal/figures/gradient.png) · [figure checksums](experiments/thermal/figure-checksums.json) | Eleven dated thermal maps and three comparison figures. Map scale fixed at 0–40 °C. Dates on the chart are individual measurements. |
| [Python modules](tooling/thermal/) · [tests](tests/test_thermal.py) | Geography, bounded discovery, processing, sensitivity analysis, figures and a single-product live replay. Existing uv environment; optional locked `thermal` dependency group supplies Matplotlib. |
| [Local React prototype](app/research/thermal/) | Standalone source and a successful local Vite build. Bound to the checkpoint outputs. Browser acceptance was pending at scope reduction. |
| `experiments/private/thermal/` on the original workstation | Preserved ignored cache, dated catalog extracts, source receipts, six-layer compressed raw windows under `windows/<product>/`, preflight Hovey results, logs and local dashboard build. Final source windows total 7,736,707 bytes. This private directory will **not travel with a clone**. Versioned output, unsigned URLs, cached-window hashes and the single-product replay provide the handoff on another machine. |

The first Hovey probe and catalog reads are preserved. Their footprints explained the control change. A transient SAS service 429 and older missing MTL JSONs were resolved by token reuse and the product MTL text fallback. Final source windows are checksummed. The final failure list is empty. Source access time, USGS generation time, local processing time and publication are separate receipt fields. Publication is null throughout.

## Reproduction and checks

From the repository root on the feature branch, this offline verification uses committed evidence and the project environment. On a fresh machine first run `uv sync --locked --group thermal` to install dependencies.

```sh
uv run --locked python -m unittest discover -s tests -p 'test_thermal.py'
```

The fixture tests cover scaling/fill, QA, projected geometry, buffer distance, zone support, deduplication, missing assets and idempotency. A separate real-observation test checks the pinned receipts and raster hashes and confirms mask alignment on the August map. To inspect the PNG and its hash locally:

```sh
shasum -a 256 experiments/thermal/figures/LC09_L2SP_022033_20260824_20260825_02_T1.png
```

If independent source retrieval is specifically needed, `uv run --locked python -m tooling.thermal.verify_live` performs **one** bounded fresh product replay in temporary ignored storage and compares scientific outputs to the committed baseline. This already passed. The measured repeat used 24 GDAL GETs, 976,984 raster bytes, six HEADs and 8.60 s processing time. Metadata and token traffic are additional. The process peaked at about 103 MB resident memory. A cached 60-scene replay took 1.94 s on the project workstation. These measurements describe this experiment only.

**Verification at checkpoint.** 102 Python tests passed including the 7 thermal tests. All 28 app tests passed. The existing production app built with two CSS minifier warnings in its existing styles; the separate research dashboard build passed. No browser result is claimed. Final output receipts for all 60 observations match the processor source SHA-256. No production write or deployment was part of verification.

## Partial work and unresolved decisions

- **Scientific validation.** Independent checked georegistration against recent optical imagery, in-situ water-skin or depth/time-matched temperature pairs, hydrodynamic validation, improved ice discrimination, water-specific retrieval comparison and a calibrated error model remain outstanding. The surviving scenes disproportionately represent clear, daylight, open-water conditions. These gaps limit operational and causal interpretations.
- **Bird/planning context.** Inspected the private Indiana EBD/SED 2016–2025 event/detection Parquet structure and existing hotspot selectors. A normalized snapshot contained 794,231 eligible grouped events statewide. Aggregate event support included Cane Ridge (2,633), Gibson Lake Wildlife Habitat (58) and Snakey Point (487); observers at one vantage can see birds elsewhere. No thermal/bird joins were performed. The 2024 Duke IRP’s proposed 2030-era changes and later retirements and its November 2026 reliability investment filing are dated planning evidence. Actual operational changes would need confirming before any before/after study. No plant-generation time series was ingested.
- **Scope left open.** The standalone final research report, thermal methodology, architecture decision record and Phase 1 plan from the original request were not completed as separate documents. This checkpoint and the source registry preserve the available findings. No recurring job, publication API, cloud migration or ecological analysis was implemented. Phase 1 operational approval remains open.
- **Cost evidence.** Stored crops, measured runtime and network bytes are available above. No production usage or billing was measured. A full operating cost model, launchd/Actions comparison and publication design are deferred.

## Exact next steps under the reduced scope

1. Read this checkpoint and open the August PNG and its matching observation receipt. Confirm that the recipient needs a dated surface-skin estimate in the fixed cores.
2. Run the offline thermal test command and compare the PNG SHA-256 above. If they pass, hand off the existing PNG, Celsius GeoTIFF, quality TIFF and receipt. Include the date, coverage, uncertainty and missing control.
3. If a hash differs, record the file, expected and observed hash and dependency versions. Preserve the original evidence. Use the single-product replay only if reacquisition is authorized and necessary. Stop after the single-map handoff.
4. If the requested claim changes to absolute water temperature calibrated for Gibson or a causal plant effect, report the missing independent matchup or operating evidence. Those are separate validation tasks.

### Continuation prompt for a new agent

> Work in the BirdAhead repository at `/Users/hmarquardt/birdahead`, or its clone, on branch `feat/thermal-habitat-observatory`. Read `AGENTS.md` and `PHASE_0_CHECKPOINT.md`; inspect Git status and preserve unrelated work. The owner reduced Phase 0 to a reproducible handoff of one existing map. Use product `LC09_L2SP_022033_20260824_20260825_02_T1`. Its PNG is in `experiments/thermal/figures/`; its two Gibson GeoTIFFs and observation.json are in the matching product directory under `experiments/thermal/observations/`. All four are committed. The original machine also has ignored raw COG windows under `experiments/private/thermal/windows/`. Run the offline thermal tests in the checkpoint, check the PNG SHA-256, inspect the map and receipt, and report the dated western/eastern medians, valid fractions, difference, retrieval uncertainty, sensitivity range and unavailable control. Treat this as a screened skin-temperature estimate with unvalidated site-specific accuracy. If checks pass, deliver the four files and stop. No historical backfill, additional research, dashboard development, production integration, merge, push or deployment is requested. Avoid printing signed asset URLs or credentials. The single-product live verifier is available only if a fresh retrieval is needed and authorized.
