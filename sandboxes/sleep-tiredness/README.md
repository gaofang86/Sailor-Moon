# Next-day reported tiredness benchmark

Author: Bakdaulet-omeraiuly.

The implemented candidate predicts the probability of a self-reported TIRED mood
endorsement on the next calendar day. It does **not** reconstruct the originally
proposed grip-strength/reaction-time/glucose composite.

**Scientific wording is a draft pending the creator's decision on that endpoint
change.** The original `SPECIFICATION.md` is preserved. The complete proposed
replacement is in [PROPOSED_SPECIFICATION.md](PROPOSED_SPECIFICATION.md).

[RESULTS.md](RESULTS.md) reports actual forward-time model comparisons, a
fresh-context agent trial, uncertainty and limitations. The measurements do not
support the claim that sleep predicts next-day tiredness well in this protocol.

## Reproduce the candidate

Run from this folder, with the repository environment installed:

```sh
uv run python fetch_data.py
uv run python prepare_table.py
uv run python build_sandbox.py
uv run python -m unittest discover -s checks -v
uv run broadbox check local/draft-sandbox
uv run broadbox pack local/draft-sandbox
```

The fetcher downloads only the daily CSV from the official LifeSnaps v4 archive.
It refuses to overwrite an existing CSV. Source hashes are verified before fitting.
The preparation code saves participant codes, source data, splits and analysis
under ignored `local/`. The builder creates a standalone runnable candidate in
`local/draft-sandbox`, with `sandbox.json`, public preceding-day observations,
seven scripted comparisons, examples, scoring and private outcome files.

The main result is equal-person Spearman rank agreement. Supporting results are
Brier probability error, accuracy and balanced accuracy. Every fitted comparison
uses only its 379 purchased labels. The trial agent used the same query budget
and the same 317 held-out days.

`pack` creates a public archive and a private archive on the computer. Neither is
pushed to this public repository. The source data, code key, purchased reports,
individual predictions and run credentials are also excluded. Nothing has been
submitted to the hackathon form.

The technical candidate passed the quick BroadBox check with no hard failures.
The scientific advisory that its scripted models fail to beat uninformed answers
on the main rank result remains visible. Creator approval of the endpoint change,
and confirmation of the final review sheet, are still pending. The independent
review performed so far was an idea review, not the final full review.

LifeSnaps source: Yfantidou et al., *Scientific Data* 9, 663 (2022),
[official v4 data](https://zenodo.org/records/7229547), CC BY 4.0.
