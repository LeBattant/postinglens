# Prompts

Each file is one prompt version: `<task>_v<number>.md`, for example `extract_v1.md`. The file
name (without `.md`) is the version that is stored with every result, so any extraction can be
traced back to the exact prompt that produced it.

Rules:

- **Never edit a released version.** Copy it to the next number (`extract_v2.md`) and change the
  copy. Results stored under `extract_v1` must keep meaning "produced by this text", and the eval
  compares versions side by side (step 2.8).
- The whole file is sent as the system prompt, so keep notes about a prompt out of the file
  (write them in this README or in the eval report instead).
- Untrusted text (the posting) never goes in a prompt file. Code adds it to the user message,
  wrapped in `<posting>` tags (see `app/llm/prompts.py`).

| Version | Used for | Notes |
|---|---|---|
| `extract_v1` | Posting requirements extraction | First version. |
| `extract_v2` | Posting requirements extraction | Languages get `required` (finding F4). Only change from v1, so the eval can attribute any difference to it. |
| `extract_v3` | Posting requirements extraction | Default from 2026-11-30 to 2026-12-15 (ADR-017): won the comparison with v2 on 9 of 12 fields. Adds the rules of `eval/LABELLING.md` that the baseline showed the model missing: alternatives are nice-to-have (F3), location is the place only (F2), no qualifiers, generic concepts, domains or gender markers (F6, F11, F15), language levels in English (F18), keep reading after a fake end of the posting (F7), and the rules in F19. The changes touch mostly different fields, so the per-field comparison shows which one helped. Its examples are deliberately not taken from the gold postings. |
| `extract_v4` | Posting requirements extraction | **Default since 2026-12-15** (ADR-031): better than v3 on both skill lists and titles in every run, on the gold set and on the held-out set. For `gpt-5.4-mini`, written from v3's errors on the gold set only. The skill rules become an ordered decision (alternative, optional, required) with the reason and worked examples (F3); human languages get their own section (F21); the title rule says what to keep; v3's level example "strong written English" is gone, because the model answered "strong" for other words (F18); a check list at the end. Its examples appear in neither the gold nor the held-out postings. |
| `profile_v1` | Structuring a CV into a candidate profile | First version. |
| `explain_v1` | Explaining a match to the candidate | **Default** (ADR-033). First version. |
| `explain_v2` | Explaining a match to the candidate | Not adopted (ADR-033): more faithful than v1 on held-out pairs, but less useful. Reads the verdict and the ranked gaps that code decides (`app/services/match_facts.py`) instead of working them out, and the profile every time, for a real example and the candidate's preferences. Written from explanations on `pairs.json`, never from `holdout_pairs.json`. Its example uses skills that are in none of the gold postings. |
| `judge_v1` | Grading match explanations (eval only) | First version: faithfulness and usefulness from 1 to 5 with anchors, seven named problems (ADR-019). Runs on a different model than the explainer. |
| `judge_v2` | Grading match explanations (eval only) | Stricter usefulness: 5 must be earned, an unranked list of four or more gaps is at most 3, four questions before grading; two named faithfulness imprecisions (ADR-020). |
