# Candidate data review

Reviewed 2026-12-01. This is a source audit and an implementation handoff, not a
validated prediction result. The existing `SPECIFICATION.md` has not been changed.
No tiredness formula, experiment budget, final split or alternative target has
been approved or entered into a BroadBox configuration.

## Findings from the actual files

| Candidate | Verified coverage | Relevance | Current limitation |
|---|---|---|---|
| LifeSnaps v4 | 7,410 daily rows, 71 IDs; 3,336 exact next-calendar-day sleep/RHR pairs across 68 IDs | The strongest candidate found in this review for exploring daily physiological prediction | RHR is not the specified tiredness composite; study-window eligibility and measurement timing still need verification |
| REST v4 | 370 daily rows, 21 IDs; 142 numeric handgrip entries; 128 same-record sleep/grip pairs across 15 IDs | An objective physical-performance measurement closer to the original topic | Only 1–13 paired records per represented person, ambiguous day identification, and incomplete handgrip coverage |
| Community WHOOP export | 404 cycle rows in 3 contributor folders; 385 rows with sleep duration, RHR and HRV | Useful for an importer or a small pilot | Three folders are not an independently verified multi-person study; cycle rows are not unique calendar days; recovery is a device score |
| PMData | The publisher describes 16 people over five months | An existing longitudinal alternative from the framework | Not downloaded or profiled in this review; no new claim about usable rows or predictive performance |

The LifeSnaps count means `minutesAsleep` on date d matched to finite `resting_hr`
on date d+1 for the same ID. It is not a same-row correlation and does not bridge
missing dates. These are coverage counts before minimum-history, enrolment-window,
or model-eligibility filters. They are not a sample size for a validated model.

The repository's original composite needs grip strength, reaction time and glucose.
None of the three downloaded sources has been established to supply that composite.
Changing to RHR or handgrip alone would change the scientific question and needs the
creator's decision. A positive result on RHR would describe that measure; it would
not establish an objective measurement of general tiredness.

## Issues that affect the build

### LifeSnaps

- The downloaded daily export has no repeated ID/date keys and no exact duplicate
  rows. There are 3,551 finite `minutesAsleep` rows and 4,422 finite `resting_hr`
  rows. Missing entries remain missing; no imputation was applied.
- Export dates run from 2021-04-08 to 2022-01-22. The study has two collection rounds;
  its title's four-month span is not four months of complete observations per
  participant. The export includes dates outside the described rounds. A study
  eligibility rule must be established before selecting the benchmark cohort.
- The 68 IDs with a next-day pair have between 1 and 215 pairs. This does not mean
  that all 68 people have enough contiguous data for a future-day test block.
- Sleep, nightly HRV, nightly heart rate and vendor stress scores can share input
  information. A feature must be available before the target measurement window.
  A vendor stress or sleep score is not an independent performance label.
- The 2,066,609-byte daily CSV was read from the official 615,037,493-byte archive
  with HTTP range requests. The ZIP member CRC was checked. The entire archive's
  published MD5 was not verified because the entire archive was not downloaded.
  The CSV SHA-256 and exact source version are in `source_summary.json`.

### REST

- The daily CSV uses commas as delimiters and quotes decimal-comma handgrip values.
  Of 142 populated grip cells, 133 use a decimal comma. Treating them as ordinary
  decimal-dot numbers incorrectly leaves just nine valid measurements. The audit
  handles this source's decimal commas explicitly.
- The initial questionnaire uses semicolons as delimiters. Parsing every file
  with the same delimiter damages its column structure.
- `weekday` repeats across weeks and cannot identify a person-day. There are also
  13 adjacent repeated weekdays within people in file order and one exact duplicate
  daily row. A row counter would invent chronology. No dates were reconstructed.
- The 128 sleep/grip pairs are same-record completeness counts. Their exact
  night-to-morning alignment has not been established. No next-day pairing claim
  is made for REST.
- The archive MD5 matches the publisher's `c32dbd9ec817ddd3ac111ecf67d222f9`.
  The actual daily export has 370 rows; the paper describes 273 questionnaire
  responses. These are different quantities and should not be substituted.

### WHOOP

- The source snapshot is pinned to the commit in `source_summary.json`.
- All 404 cycle-start timestamps are distinct, but grouping by contributor and
  cycle-start calendar date has 79 excess rows. A join on calendar date alone
  would not preserve one-row-per-person-day grain.
- One contribution was converted from API snapshots and lacks a workout file;
  schemas and missingness must be checked per contribution.
- WHOOP's official documentation says its recovery score incorporates measures
  including RHR and HRV. Predicting recovery from its components would partly
  reproduce the vendor's calculation. Recovery also references an associated
  sleep, so it must not be assumed to be an independent next-day performance test.

## Work completed

- Downloaded REST and the community WHOOP snapshot into ignored `local/sources/`.
- Downloaded only the official LifeSnaps daily CSV and retained its source receipt.
- Added `audit_data_sources.py`, which checks schemas, finite measurements,
  missingness, duplicates, coverage and exact calendar-day matching. Its default
  full output stays under `local/`; its optional shareable summary uses an
  explicit allowlist of aggregates and provenance.
- Added `fetch_lifesnaps_daily.py`, which keeps certificate verification enabled,
  requires partial-content responses and refuses a full-archive fallback.
- Added ten regression tests covering decimal commas, delimiters, malformed CSV,
  missing values, duplicates and exact next-day joins.
- Saved aggregate findings in `source_summary.json`, with no participant rows,
  contributor labels or outcome values.

## Remaining work, in dependency order

1. The creator selects a data source and an outcome. The present tiredness
   composite remains unsupported; LifeSnaps RHR is an exploratory proposal.
2. Verify measurement windows, eligibility dates, units and the feature allowlist
   against the chosen source. Confirm how a person's usual level is computed.
3. Establish a unique person/day table, cleaning rules, minimum usable history,
   chronological held-out block, gap and experiment budget.
4. Compare candidate predictors with the constant-person baseline, persistence,
   day position and other named shortcuts on development splits. Report variation
   across splits; no predictive score has been computed in this review.
5. Implement the approved replay configuration and any required preparation or
   evaluation functions. Keep inputs and hidden outcomes in their proper folders.
6. Run BroadBox checks, show the creator the generated review sheet, then perform
   the optional no-experiment comparison and independent review as applicable.
7. Package only after the required checks and creator decisions are resolved.

`uv run broadbox check --no-write` currently reports one hard failure: there is
no `sandbox.json`. This is not a ready sandbox or a successful BroadBox check.
The audit tests pass, but they do not replace BroadBox's scientific and runtime
checks. The source-review material must also be reviewed before packaging: any
source information not meant for the eventual agent belongs in `local/`.

## Reproduction

Run these in this sandbox's folder. They create files only on the local computer.
The audit expects the three sources to have been downloaded to `local/sources/`.

```sh
python3 fetch_lifesnaps_daily.py
python3 audit_data_sources.py --summary source_summary.json
python3 -m unittest discover -s checks -v
```

The LifeSnaps fetcher refuses to overwrite an existing CSV. The audit does not
download data, mutate the original files, construct targets, split data or publish
participant-level records.

## Primary sources

- [LifeSnaps v4 official data and licence](https://zenodo.org/records/7229547)
- [LifeSnaps study and collection rounds](https://pmc.ncbi.nlm.nih.gov/articles/PMC9622868/)
- [REST v4 official data and licence](https://zenodo.org/records/16937033)
- [REST measurement protocol and file descriptions](https://pmc.ncbi.nlm.nih.gov/articles/PMC13066368/)
- [Community WHOOP source and licence](https://github.com/tanarchytan/whoop-dataset)
- [Official WHOOP recovery definition](https://developer.whoop.com/docs/developing/user-data/recovery/)
- [PMData publisher](https://datasets.simula.no/pmdata/)
