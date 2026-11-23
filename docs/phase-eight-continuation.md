# Phase Eight continuation — approval evidence and delivery gate

November 20, 2026. **Blocked/unavailable: approval scope and regional source delivery.** The owner reports eBird approval. The actual approval and submitted project description were unavailable in the inspected local locations, so no service entitlement, date/geographic scope or public eligibility has been inferred. This is a continuation from `1d45aab` on `main` at `c542a48`, retaining all six subsequent commits. Fetch confirmed local and remote main agreed before this work.

**Update, November 22, 2026:** a real EBD/SED delivery is now present and was processed privately. Denominators and frequencies were measured against all seven references; the release gate is still closed because approval documentation remains absent and the denominators are not identical. See [the delivered-pair section](#delivered-ebdsed-pair--measured-processing-november-22-2026).

## Approval scope

| Question | Established evidence | Remaining evidence |
| --- | --- | --- |
| EBD access and regional extracts | Owner reports approval; official documentation supports project requests/direct regional delivery | Actual approval, submitted intended use and delivery instructions |
| Matching Sampling Event Data | Official download guide offers checklist-level SED separately | Confirmation that the delivered pair shares release, scope and population |
| Dates and geography | Requested pilot is seven Indiana counties, all species/months, 2016–2025 | Approved dates/counties and whether complete Indiana is covered |
| Public noncommercial historical derivatives | General EBD terms permit derived distribution with the same terms, require dataset citation and restrict use to the requested purpose | Actual submitted public educational purpose, grant conditions and dataset-specific citation |
| S&T website/PWA and offline use | Separate 2023 terms require prior written consent for website/app data products and redistribution of modified products | Any specific written S&T consent; EBD approval does not establish it |
| Conditions and attribution | General terms require reading supporting metadata, acknowledgement and sending published products to Cornell | Grant-specific limits, metadata, citations, refresh/expiry and any additional obligations |

**Verified documentation, retrieved November 20:** [official download guide](https://support.ebird.org/en/support/solutions/articles/48000838205-download-ebird-data), [EBD terms, last updated November 9, 2020](https://www.birds.cornell.edu/home/ebird-data-access-terms-of-use/), and [S&T terms dated November 15, 2023, sections 2 and 3(d)](https://is-ebird-wordpress-prod-s3.s3.amazonaws.com/wp-content/uploads/sites/55/2021/07/eBird-Status-Trends-Terms-of-Use-2023-Updates_20231115_FINAL.pdf). The current S&T terms landing page was unavailable to the research browser; the older readable PDF is not proof that the owner's grant incorporates that version. General documentation cannot identify an account's actual approval. No authenticated portal was inspected or scraped, no endpoint guessed, and no message sent to Cornell.

The [approval handoff checklist](phase-eight-owner-request.md#approval-handoff--november-20-2026) specifies exactly what the owner must supply. Reuse the approved request and any existing delivery rather than resubmitting the historical request.

## Local inspection and resource measurements

**Observed experiment:** recursive filename/metadata inspection covered all 31 files under `experiments/private/geography/` and 4,721 files under Downloads. No relevant approval or regional EBD/SED pair was found. Documents returned a permission error before any files could be inspected; its contents remain **unavailable**, not confirmed absent. Project-cache inspection also found no source snapshot/acquisition plan. No eBird account session or unrelated private document was read. These searches cannot exclude an approval email, an unrecognized filename or another owner-chosen storage location.

The fresh [sanitized evidence](../experiments/phase-eight-continuation.json) records **132,869,361,664 bytes free (132.87 GB decimal)**, 16 GiB physical memory and eight logical CPUs. Existing ceilings remain 64 MB transfer/run, 500 MB combined expanded input, 20 GB free-disk reserve, DuckDB 2,048 MB/two threads and 4 GB spill. EBD/SED compressed/expanded sizes, expected processing time and peak memory remain unknown. Free disk alone does not authorize a transfer or establish that Indiana fits. No ceiling was increased.

No new bulk bytes were transferred. The six existing modeled raster/calendar hashes and seven raw histogram hashes were inventoried offline; no S&T data were fetched again. Approval documents and signed delivery instructions, when supplied, belong in ignored private storage. No reproducible EBD source manifest can be completed until the actual pair and release metadata exist; the existing snapshot template remains unfilled.

## Validation and publication candidate

**Observed experiment:** the existing validation module was run without a build and reported `blocked_source_unavailable`. All seven private reference profiles were independently inventoried and hashed: 48 native periods each, 2016–2025, 79,868 summed reference sample counts. Current teaching-reference projections contain 100 species per county; this is reference inventory, not measured statewide EBD species coverage.

| County | Code | Sum of reference sample counts |
| --- | --- | ---: |
| Gibson | US-IN-051 | 14,238 |
| Greene | US-IN-055 | 21,947 |
| Knox | US-IN-083 | 3,074 |
| Pike | US-IN-125 | 2,584 |
| Posey | US-IN-129 | 2,842 |
| Vanderburgh | US-IN-163 | 22,222 |
| Warrick | US-IN-173 | 12,961 |

Actual EBD/SED ingestion, DuckDB/Parquet aggregation, denominator comparisons and subsequent frequency comparisons **could not run**. Discrepancies are unmeasured, rather than zero. Synthetic integration checks do not establish reference parity. Once delivery is available, use the [existing runbook](phase-eight.md#operations-and-rollout): pilot build first, denominator-first validation across all seven counties, investigate mismatches, then configure Indiana only if the source covers it. Retain taxonomy holds, native calendars, sample support and explicit parent fallback. Discovery remains independent of teaching/media, and modeled estimates remain a separate signal.

| Publication gate | Current result |
| --- | --- |
| New historical geographic/species coverage | None generated; Indiana coverage and species count unmeasured |
| Real-source validation | Unavailable; seven references intact, no parity claim |
| Dataset size and processing cost | No EBD/SED acquired, normalized or published; size/time/memory unavailable; no paid services used |
| Public-use permission | Actual historical grant scope unverified; S&T written web/app consent unavailable |
| Validated publication candidate | Unavailable; no build, validation acceptance or eligible package |
| Indiana ready for release authorization | **No**; approval/delivery, measured validation and public eligibility remain blockers |

**Observed local verification:** 87 Python tests, 28 application tests and the TypeScript/Vite production build passed. The build reported two existing CSS minifier warnings about unexpected `@media`; no styles were changed in this continuation. These checks exercise ingestion/aggregation fixtures and existing public, private-progress, offline and Road Trip behavior; they are not real-source validation or a physical-device test. Runtime code, learner data, accepted media and active catalog were not changed. The GitHub repository variable `CLOUDFLARE_DEPLOY_ENABLED` was observed `false` before and after the handoff; no deployment, publication, workflow dispatch, resource change, rollback, backup change or token-scope change was performed.

Reproduce the offline status and compatibility checks without source downloads:

```sh
uv run python -m tooling.geographic_validation --output experiments/private/geography/continuation-validation.json
uv run python -c 'import json; from tooling.geographic_sources import preflight; print(json.dumps(preflight(), indent=2))'
uv run python -m unittest discover -s tests
npm test --prefix app
npm run build --prefix app
gh variable get CLOUDFLARE_DEPLOY_ENABLED --repo hmarquardt/birdahead
```

## Delivered EBD/SED pair — measured processing, November 22, 2026

**Observed experiment: a genuine provider delivery was processed privately; public release remains blocked.** One file had been placed in the repository root: `ebd_US-IN_201601_202512_smp_relOct-2026.zip`, 709,557,235 bytes, SHA-256 `a5e4de9f85e7cb9a1fc63d6c1efac9593fbe1a522c6547291d0e44d0f94d358e`. Inspecting the archive shows it is an eBird Basic Dataset delivery, **not** an approval document. It contains the observation table (5,957,875,299 bytes, SHA-256 `ccc42b14682f53f87e1d959ab9c22c1ca74fd44304f598e4e9ef9e5b576c8d0f`), the matching sampling-event table (297,073,240 bytes, SHA-256 `3dc00ba1dd60a5e94b156b77bf00dd80f1fc0677fd608930b30d6d1ebec0f5b8`), `recommended_citation.txt`, `terms_of_use.txt`, `Protocols.txt`, `IBACodes.txt`, `USFWSCodes.txt`, `BCRCodes.txt`, `BirdLifeKBACodes.txt` and `eBird_Basic_Dataset_Metadata_v1.16.pdf`. Both tables share one release, the state US-IN, all 92 counties and 2016-01-01–2025-12-31, and the latest `LAST EDITED DATE` is 2026-11-14, so the delivery is contemporaneous with the November references.

The archive, its expanded tables, the reviewed crosswalk, the build and the validation report live under ignored `experiments/private/geography/ebd/`. No raw observations, checklists, coordinates, grant records or provider links are committed. **No approval letter, submitted project description or delivery instruction was supplied**, so grant scope, public derived-product permission and the separate Status and Trends website/PWA consent all remain unverified. The build records `evidence: real_ebd_sed_grant_unverified`, a fail-closed marker that also makes `tooling.geographic_release` refuse publication.

### What the delivery contains

| Measurement | Observed value |
| --- | ---: |
| Observation rows | 15,347,561 |
| Checklist (sampling-event) rows | 1,175,915 |
| Complete checklists (`ALL SPECIES REPORTED` = 1) | 888,546 |
| Rows carrying a shared `GROUP IDENTIFIER` | 212,584 |
| Presence markers (`OBSERVATION COUNT` = X) | 347,340 |
| Delivered rows with `APPROVED` = 1 | 15,347,561 (all) |
| Counties / date range | 92 / 2016-01-01–2025-12-31 |
| Protocol codes present | P22 553,582; P21 360,640; P20 232,401; P62 22,833; eight rare codes |
| Source taxon categories (observation rows) | species 14,990,667; issf 220,724; domestic 65,511; spuh 48,568; slash 12,733; form 7,516; hybrid 1,842 |

The state observation table is 5.96 GB expanded, so the pilot used a measured input ceiling of 6,600,000,000 bytes (declared artifacts 6.255 GB), a 20 GB free-disk reserve (122.2 GB free after processing), DuckDB 6,144 MB, two threads and a 20 GB spill ceiling. No paid service, deployment, publication or additional dataset was used.

### Processing architecture reused, with bounded additions

- `tooling.geographic_sources extract` writes only explicitly named archive members, each inside the input ceiling and disk reserve, and never over an existing immutable file. It records archive and member sizes/checksums in a private extraction receipt. `unpack` keeps its deliberate single-text-member behaviour.
- `tooling.geographic_crosswalk` derives a reviewed scientific-concept crosswalk from the delivered observations and the pinned eBird 2026 authority (11,201 species). It keys on **scientific name and source category**: 674 name/category pairs resolve to 491 accepted pairs covering 393 species, 173 unresolved and 10 excluded. Species-group (spuh), slash and hybrid concepts stay unresolved with no inferred detection; infraspecific records roll to an exactly matching species parent; a domestic/feral category is kept only when the source reports that name no other way.
- `tooling.geographic_engine` now carries `CATEGORY` through the source projection and joins the crosswalk on both name and category. The previous projection would also have failed on the provider's trailing-delimiter header; empty header names now receive an explicit placeholder so the strict all-text read remains valid. Both defects have focused regressions.
- Build `7d4d46c5340d772f11e1dffed01b8e4975f3b253852ba00bf6b6d860dcda91f5` produced 1,175,915 parsed checklist rows, 794,231 eligible events, 12,449,278 distinct species detections and 183 held taxonomy concepts in **58 seconds** at a sampled peak of about 0.8 GB resident memory. Extraction took about 60 seconds, the crosswalk 11 seconds and validation 0.3 seconds. Output was 220 Parquet parts, 2.9 MB.
- `tooling.geographic_validation` gained a recorded partial-frequency diagnostic. It never relaxes the gate: the frequency gate still requires every denominator to match, and the diagnostic is labelled as such.

The crosswalk rule was corrected by measurement rather than assumption. Rock Pigeon is delivered only as a domestic-category concept and the public barchart publishes its species row, so a blanket domestic exclusion was wrong. Conversely, including Mallard's domestic-category rows inflated exactly 29 frequency cells. Keying on the source category reproduces the reference in both cases.

### Denominator-first validation

The complete-checklist denominator is confirmed by the data: shared checklists counted once, every county and month, with no effort filter. Measured against the seven 2016–2025 references:

| Definition | Total | Exact native bins |
| --- | ---: | ---: |
| All checklists (any completeness) | 112,752 | 0 / 336 |
| Complete checklists, shared checklists counted separately | 90,527 | 29 / 336 |
| Complete checklists, shared checklists counted once | 79,186 | 318 / 336 |
| Complete, modern protocols only (P20/P21/P22) | 88,809 | 27 / 336 |
| Reference | 79,868 | — |

The accepted engine build is stricter still, because it holds every member of a shared group whose members disagree on date, hotspot, coordinates, protocol, duration, distance or observer count: 78,887 samples across the seven counties, **241 of 336 native bins exact**, 981 fewer samples than the references (−1.23%).

| County | Reference | Measured | Difference | Exact bins |
| --- | ---: | ---: | ---: | ---: |
| Gibson (US-IN-051) | 14,238 | 14,137 | −101 | 33/48 |
| Greene (US-IN-055) | 21,947 | 21,642 | −305 | 2/48 |
| Knox (US-IN-083) | 3,074 | 3,059 | −15 | 45/48 |
| Pike (US-IN-125) | 2,584 | 2,562 | −22 | 43/48 |
| Posey (US-IN-129) | 2,842 | 2,787 | −55 | 45/48 |
| Vanderburgh (US-IN-163) | 22,222 | 21,860 | −362 | 33/48 |
| Warrick (US-IN-173) | 12,961 | 12,840 | −121 | 40/48 |
| **Total** | **79,868** | **78,887** | **−981** | **241/336** |

Two measured causes explain the shortfall, and neither is parity:

1. **The public barchart counts more checklist units than the delivered EBD contains in mid-February.** Native bins 6–8 are 8–21 February, the Great Backyard Bird Count window in every year 2016–2025. They account for 702 of the 981 missing samples. In Vanderburgh bin 7 the reference reports 887 samples while the delivered sampling table contains 807 checklists and 645 shared-deduplicated complete units, so no EBD-derived definition reaches the reference there. The most plausible explanation is that GBBC-window records counted by the public barchart are absent from this EBD delivery; that remains a hypothesis, not provider-confirmed.
2. **The engine's shared-group rules cost 299 samples.** 1,983 complete shared groups statewide have members that disagree on effort metadata and are held by design; those account for 289 of the 299 pilot samples, 242 of them in Greene County, which is why Greene matches only 2 of 48 bins while six counties match 33–45. The remaining 10 are groups where one member is marked incomplete. Relaxing the rule would change the accepted numerator/denominator population, so it is left as an owner decision rather than applied unilaterally.

**Frequency comparison where denominators match:** on the 241 bins whose measured denominator equals the reference, 23,657 reference cells across 99 species agree with the engine's reporting frequency at the source's 7-decimal precision (maximum absolute difference 4.99e-8). The numerator, taxonomy, shared-event deduplication and native-bin pipeline therefore reproduce the published product exactly and are not the source of the discrepancy.

**One reference species cannot be reproduced:** Whooping Crane has no row in the delivered Indiana EBD although the reference barchart reports non-zero frequencies, consistent with provider suppression of sensitive-species records. Coverage for that species stays unavailable rather than zero.

### Release status after the delivery

| Gate | Result |
| --- | --- |
| Real source and matching SED | Present, coherent and processed |
| Numerator/frequency fidelity | Exact on every comparable cell |
| Denominator parity | Not achieved: 241/336 bins, −981 samples, causes recorded |
| Approval/grant scope | Unavailable; provider terms only |
| Public derived-product permission | Unverified |
| S&T website/PWA consent | Unavailable and independent |
| Statewide Indiana profiles | **Deliberately not generated**; the reference gate is not cleared |
| Publication candidate | None; `CLOUDFLARE_DEPLOY_ENABLED` remains `false` |

Sanitized evidence: [delivery and validation measurements](../experiments/phase-eight-ebd-delivery.json), [seven-county validation report](../experiments/phase-eight-validation.json), [resource preflight](../experiments/phase-eight-resources.json).

### Remaining owner actions

1. Supply the approval letter or saved project record with its conditions, **plus the project description that was actually submitted**, under ignored `experiments/private/geography/ebd/`. That is the only document that can turn the provider terms into a scoped grant for BirdAhead's intended use.
2. Decide whether the Great Backyard Bird Count window difference matters for the release decision, or ask eBird support why the public county barchart counts more mid-February checklist units than the delivered sampling table.
3. Decide whether the shared-group rule should keep holding groups with inconsistent effort metadata (current behaviour, 289 of the 299 pilot samples) or move to identity-only consistency.
4. Provide any written Status and Trends consent separately; the historical lane does not depend on it.

Reproduce the private-snapshot steps without re-downloading anything:

```sh
uv run python -m tooling.geographic_sources extract --source experiments/private/geography/ebd/source/ebd_US-IN_201601_202512_smp_relOct-2026.zip --output experiments/private/geography/ebd/relOct-2026 --member ebd_US-IN_201601_202512_smp_relOct-2026.txt --member ebd_US-IN_201601_202512_smp_relOct-2026_sampling.txt --max-input-bytes 7000000000
uv run python -m tooling.geographic_crosswalk --ebd experiments/private/geography/ebd/relOct-2026/ebd_US-IN_201601_202512_smp_relOct-2026.txt --taxonomy <cached ebird taxonomy json> --output experiments/private/geography/ebd/crosswalk-2026.csv --taxonomy-version 2026
uv run python -m tooling.geographic_engine --snapshot experiments/private/geography/ebd/snapshot.json --config config/geography/reference-pilot.json --max-input-bytes 6600000000 --memory-mb 6144 --max-spill-bytes 20000000000
uv run python -m tooling.geographic_validation --build experiments/private/geography/engine/builds/7d4d46c5340d772f11e1dffed01b8e4975f3b253852ba00bf6b6d860dcda91f5
```

