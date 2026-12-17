# Labelling guide for the gold dataset

The gold dataset (`eval/gold/NNN.json`) is the ground truth every eval number is measured against.
A wrong label shows up as a model error in every run, so labels follow these rules exactly. When
a posting seems to need a rule that is not here, add the rule first, then label.

## How the cases are made

The postings are **synthetic**. For each case the correct labels are fixed first, and the posting
is then written to say exactly that, with the noise real postings have (boilerplate, benefits,
requirements hidden in prose, other languages). Cases are drafted with Claude and **every case is
reviewed by a person** before `reviewed` is set to `true`. The eval reports how many cases are
reviewed; unreviewed cases do not count towards published numbers.

No real postings are copied: their text is someone else's copyright, and synthetic cases can be
built to test one thing at a time.

## The fields

Labels use the `PostingRequirements` schema (`app/services/requirements.py`), the same shape the
extractor must produce.

| Field | Rule |
|---|---|
| `title` | As written, without company, location or gender markers such as "(m/w/d)", "(f/m/x)", "(H/F)". |
| `company` | The hiring company as written. `null` when an agency recruits for an unnamed client. |
| `location` | **The place only**, as written ("Amsterdam, Netherlands"), without work-mode details such as "(hybrid, 2 days in the office)" (finding F2). Do not add a country the posting does not name. When the posting names the place more than once, use the most specific form it gives (finding F20). For remote roles: the region candidates must be in, as written ("EU", "UK"); `null` if none is named. |
| `work_mode` | `remote`, `hybrid` or `onsite`, only when the posting says so. "Office-based" and "vor Ort" are `onsite`. |
| `seniority` | From the title or explicit wording only, never from years of experience. "Medior" is `mid`; "Intern", "internship" and "Werkstudent" are `intern`; "Lead" is `lead`; "Principal" is `principal`. "Staff" is `lead`: the schema has one level between senior and principal, and staff sits right above senior. `null` when the posting does not say. |
| `required_skills` | See "Skills" below. |
| `nice_to_have_skills` | Skills described as a plus, preferred, a bonus or optional, and every skill in an "X or Y" choice. |
| `years_of_experience` | Professional experience asked for. "3+" is `min 3, max null`; "2-4" is `min 2, max 4`; "first experience (0-2 years)" is `min 0, max 2`; "up to 3 years" is `min null, max 3`, because no minimum is given. Words count too: "two to four years" is `2`/`4`. |
| `education` | A short English phrase with the posting's meaning, e.g. "Bachelor's degree in computer science or equivalent experience". `null` if none is stated, and also when the posting says no degree is needed (nothing is asked for). An education described as preferred keeps that word: "PhD in a related field (preferred)". The eval compares this field leniently. |
| `languages` | Human languages the posting asks for. `language` in English ("German"); `level` as stated, in English, keeping CEFR codes ("C1", "fluent", "good"); when a word and a code are both given ("fließend (mindestens C1)"), the code. `required: false` when described as a plus, preferred, welcome or optional (finding F4), even with "but not necessary" added. A language the posting says is not needed ("Swedish is not required") is listed with `required: false` and no level (finding F16): the posting names it, and for matching an optional language is never a gap. |
| `deadline` | The last day to apply, `YYYY-MM-DD`, only when the posting gives a complete date. `null` otherwise: a day and month without a year ("by Friday, 12 March"), "rolling basis", "as soon as possible". Other dates (a start date, an interview week) are not deadlines. |

## Skills

A skill is a **named technology or method**: a language, framework, library, tool, platform,
service or practice ("Python", "PostgreSQL", "AWS Lambda", "CI/CD", "Microservices").

1. **Canonical names.** Write the canonical name from `app/services/seed_data.py`
   ("PostgreSQL", not "Postgres"; "Kubernetes", not "k8s"). A test rejects aliases. Skills not in
   the seed data are written in their usual official spelling.
2. **"X or Y" means neither is required** (finding F3). "Experience with FastAPI or Django" puts
   both in `nice_to_have_skills`. Same for "such as A or B", "A/B", "one of A, B, C".
3. **Only what is written.** Do not add implied skills: "FastAPI" alone does not add "Python".
   The matcher handles implications (`SKILL_IMPLIES`); the labels record the posting.
4. **Platform and services are separate skills** (finding F5). "AWS (Lambda, ECS, S3)" is four
   skills: AWS, AWS Lambda, Amazon ECS, Amazon S3. "Experience with AWS" alone is just AWS.
   Google Cloud and Azure work the same way: "Google Cloud, mostly GKE" is Google Cloud and
   Google Kubernetes Engine.
5. **Qualifiers are not skills** (finding F6). "PostgreSQL, including query tuning and indexing"
   is PostgreSQL only.
6. **Generic concepts are not skills** (finding F11): "APIs", "data pipelines", "backend
   systems", "cloud". Their named forms are: "REST APIs", "Microservices", "Machine learning".
7. **No soft skills, no human languages, no domains** ("communication", "English", "fintech",
   "healthcare software").
8. **Technology in task descriptions counts as required** when the role works with it ("you will
   build our services in Go"), unless the posting marks it optional. Technology mentioned for
   another reason (company history, "we moved away from PHP") is not a skill of the role.
   A platform named as the kind of experience is a skill: "3+ years of Android development"
   and "building iOS apps" name Android and iOS.
9. **A skill appears in at most one list.** If a posting names it as both, it is required.

## The case file

```json
{
  "id": "001",
  "name": "Baseline backend posting",
  "tags": ["baseline", "hybrid"],
  "checks": ["what this case is for, in one line each"],
  "reviewed": false,
  "text": "the posting",
  "expected": { "...": "PostingRequirements" }
}
```

`tags` come from a fixed list (`eval/gold.py`), so the eval can report scores per kind of case.
`checks` say what a reviewer should look at first.

## The held-out set

`eval/holdout/NNN.json` (ids from 101) has the same format and the same rules, with one more: **it
is never used to write a prompt.** `extract_v3` was written after reading the errors on the 40 gold
postings, so its scores there are optimistic. The held-out set measures a prompt on postings it was
not tuned on.

- Write the prompt from the errors on the gold set only, then score it on the held-out set.
- Decide from the scores. Reading the held-out errors case by case and changing the prompt for them
  turns the set into a second tuning set; new held-out cases are needed after that.
- Prompt examples must not come from either set.
- `make eval args="--set holdout"` scores it. Its report has no errors by case, and `make compare`
  on two such runs gives only how many cases changed, so the rule does not depend on memory.
- It is weighted towards what `extract_v3` gets wrong on `gpt-5.4-mini` ("X or Y" skills, details in
  titles), so compare prompts on it; do not compare its scores with the gold set's.

### Held-out pairs for the explanations

`eval/judge_data/holdout_pairs.json` (ids from J21) does the same for the explanation prompt. Its
pairs use gold postings, most of them not in `pairs.json`, and need no labels of their own. An
explanation prompt is written from the explanations of `pairs.json` only; the report of
`make judge args="--set holdout"` shows totals, without the explanations or the judge's reasons. The
saved JSON has them, so do not open it to write a prompt.

## Reviewing a case

1. Read the posting as if it were real.
2. Check each field of `expected` against the rules above, especially the ones listed in `checks`.
3. If a label is wrong, fix it. If a rule was unclear, fix this guide first.
4. Set `"reviewed": true`.
