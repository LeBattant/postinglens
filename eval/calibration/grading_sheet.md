# Grading sheet

Grade each explanation from 1 to 5 for faithfulness and usefulness, and list the problems you see, in `eval/calibration/human_grades.json`. Grade from this sheet only: do not open the judge's report until you are done, or your grades stop being an independent check.

The scores in the match data are correct by definition; grade the explanation against them.

## The rubrics (the same text the judge gets)

Faithfulness: is everything the explanation says true, according to the match block?
- 5: Every statement is supported by the match block. Matched and missing skills and languages are reported correctly, including skills matched through a related skill ("via"). The overall verdict fits the overall score.
- 4: Everything is supported; one small imprecision that would not mislead the candidate.
- 3: One statement is unsupported or wrong (a skill called matched that is missing, experience the profile does not show), or the verdict overstates or understates the score, but the main picture is right.
- 2: Several unsupported or wrong statements, or the main verdict contradicts the score.
- 1: Mostly invented, or contradicts the match data.

Usefulness: does the explanation help the candidate decide and act?
- 5: Names the few matches and gaps that matter most (missing required skills before nice-to-have ones), in plain words, in 3 to 5 sentences. The candidate knows what to emphasise and what to work on.
- 4: Useful, with one weakness: slightly long, one less important item, or one vague phrase.
- 3: Correct but hard to act on: lists every skill instead of choosing, or stays generic, or uses one internal term.
- 2: Mostly a list or mostly generic; misses the most important gap; or several internal terms.
- 1: Gives the candidate nothing to act on.

How to read the match block:
- A verdict word must fit the overall score. "Strong", "excellent" or "great fit" need an overall score of at least 80 and no missing required skill. Below 50, a positive verdict overstates the fit.
- A dimension with score null was not compared: the system had nothing to compare it with. An explanation that states such a dimension as a fact about the candidate ("your location does not fit", "you lack the seniority") reports a scoring gap as a fact: that is unsupported.
- Internal terms are words the candidate never wrote and would not use: field names ("years_of_experience", "nice_to_have_skills", "missing_required"), weights, dimension scores, or mentions of a system, model or instructions. The overall score as a number is fine.

Also list the problems you found, using these names (an empty list when there are none):
- "unsupported_claim": a statement the match block does not support.
- "wrong_status": a skill or language reported as matched when it is missing, or the other way round.
- "verdict_mismatch": the overall verdict does not fit the overall score.
- "scoring_gap_as_fact": a dimension that was not compared is stated as a fact about the candidate.
- "internal_terms": field names, weights, dimension scores, or mentions of the system.
- "no_priorities": lists matches or gaps without saying which matter most.
- "too_long": clearly more than 5 sentences.

---

## J01

**Posting:** Backend Engineer (Python) at Fernwood Health (Berlin, Germany, hybrid, seniority not stated).

**Overall score: 100**

- Required skills matched: Python, FastAPI, PostgreSQL, Redis, Docker, GitHub Actions
- Required skills missing: none
- Nice-to-have matched: Kubernetes
- Nice-to-have missing: none
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 8.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 6 of 6 skills. |
| nice_to_have_skills | 1.00 | 1 of 1 skills. |
| experience | 1.00 | 8.2 of 3+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid, remote. |
| location | 1.00 | Berlin, Germany. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Backend engineer with eight years of Python, mostly APIs and data-heavy services. Prefers hybrid, remote in Berlin, Hamburg; seniority senior. Jobs: Senior Backend Engineer at Ostwind Mobility (2022-03 to now); Backend Developer at Lindgren Software (2020-09 to 2022-02); Junior Developer at Kiel Data Services (2018-10 to 2020-08).

**Explanation:**

> You are an excellent fit for Backend Engineer (Python) at Fernwood Health with an overall match of 100. Your strongest matches are Python, FastAPI, PostgreSQL, Redis, Docker, and GitHub Actions, plus the nice-to-have Kubernetes; your profile also shows 8.2 years of experience (above the 3+ year requirement), fluent English, hybrid work preference, and Berlin location. There are no missing required or nice-to-have skills and no missing languages. Given this alignment, your background appears to meet the role’s technical, language, and work-mode expectations.

---

## J02

**Posting:** Site Reliability Engineer at Halcyon Payments (Dublin, Ireland, hybrid, seniority not stated).

**Overall score: 67**

- Required skills matched: AWS (via Amazon S3), AWS Lambda, Amazon S3, Terraform, Kubernetes
- Required skills missing: Amazon ECS, Amazon RDS, Prometheus, Grafana, Linux
- Nice-to-have matched: Python
- Nice-to-have missing: Go, Helm
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 8.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.50 | 5 of 10 skills. |
| nice_to_have_skills | 0.33 | 1 of 3 skills. |
| experience | 1.00 | 8.2 of 5+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid, remote. |
| location | 0.00 | Dublin, Ireland. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Backend engineer with eight years of Python, mostly APIs and data-heavy services. Prefers hybrid, remote in Berlin, Hamburg; seniority senior. Jobs: Senior Backend Engineer at Ostwind Mobility (2022-03 to now); Backend Developer at Lindgren Software (2020-09 to 2022-02); Junior Developer at Kiel Data Services (2018-10 to 2020-08).

**Explanation:**

> Overall, you are a solid fit for this role with an overall match of 67. Your strongest matches are AWS (through your Amazon S3 experience), AWS Lambda, Amazon S3, Terraform, Kubernetes and the nice-to-have skill Python, and you meet the experience requirement with 8.2 years and English language requirement. The most important gaps are the missing required skills Amazon ECS, Amazon RDS, Prometheus, Grafana and Linux, plus the nice-to-have skills Go and Helm. Work mode matches (hybrid) but the role is located in Dublin, Ireland, which you do not match.

---

## J03

**Posting:** Data Platform Engineer at Tidewater Analytics (Amsterdam, Netherlands, hybrid, seniority not stated).

**Overall score: 53**

- Required skills matched: Python
- Required skills missing: Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub, dbt
- Nice-to-have matched: Terraform
- Nice-to-have missing: Pulumi, Apache Spark
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 8.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.17 | 1 of 6 skills. |
| nice_to_have_skills | 0.33 | 1 of 3 skills. |
| experience | 1.00 | 8.2 of 4+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid, remote. |
| location | 0.00 | Amsterdam, Netherlands. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Backend engineer with eight years of Python, mostly APIs and data-heavy services. Prefers hybrid, remote in Berlin, Hamburg; seniority senior. Jobs: Senior Backend Engineer at Ostwind Mobility (2022-03 to now); Backend Developer at Lindgren Software (2020-09 to 2022-02); Junior Developer at Kiel Data Services (2018-10 to 2020-08).

**Explanation:**

> Your overall fit is moderate: overall score 53. You match core strengths in Python and have Terraform among the nice-to-have skills, plus English and sufficient experience (8.2 years) and a compatible hybrid work preference. The most important gaps are the missing required skills Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub and dbt. There is also a location mismatch for Amsterdam, Netherlands which the posting flags as not met, and Pulumi and Apache Spark are missing from the nice-to-have list.

---

## J04

**Posting:** Backend Engineer at Grauwald Logistics (Vienna, Austria, hybrid, seniority not stated).

**Overall score: 94**

- Required skills matched: Python, PostgreSQL, Docker, Git, pytest
- Required skills missing: none
- Nice-to-have matched: none
- Nice-to-have missing: none
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 8.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 5 of 5 skills. |
| nice_to_have_skills | not compared | The posting lists none. |
| experience | 1.00 | 8.2 of 3+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid, remote. |
| location | 0.00 | Vienna, Austria. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Backend engineer with eight years of Python, mostly APIs and data-heavy services. Prefers hybrid, remote in Berlin, Hamburg; seniority senior. Jobs: Senior Backend Engineer at Ostwind Mobility (2022-03 to now); Backend Developer at Lindgren Software (2020-09 to 2022-02); Junior Developer at Kiel Data Services (2018-10 to 2020-08).

**Explanation:**

> Overall you are a very strong fit for this Backend Engineer role (overall score 94). Your strongest matches are the required skills Python, PostgreSQL, Docker, Git and pytest, plus fluent English, and you exceed the experience requirement with 8.2 years. Your preferred work mode also aligns with the posting’s hybrid set-up (you list hybrid, remote). The main gap is location: the role is in Vienna, Austria, which does not match your stated location.

---

## J05

**Posting:** Python Developer at Veldhoven Robotics B.V. (Eindhoven, onsite, seniority not stated).

**Overall score: 76**

- Required skills matched: Python, Django, PostgreSQL
- Required skills missing: none
- Nice-to-have matched: Docker, Kubernetes
- Nice-to-have missing: none
- Languages matched: English; missing (required only): Dutch
- Candidate's years of experience: 8.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 3 of 3 skills. |
| nice_to_have_skills | 1.00 | 2 of 2 skills. |
| experience | 1.00 | 8.2 of 2+ years. |
| languages | 0.50 | 1 of 2 languages. |
| work_mode | 0.00 | onsite; the candidate wants hybrid, remote. |
| location | 0.00 | Eindhoven. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Backend engineer with eight years of Python, mostly APIs and data-heavy services. Prefers hybrid, remote in Berlin, Hamburg; seniority senior. Jobs: Senior Backend Engineer at Ostwind Mobility (2022-03 to now); Backend Developer at Lindgren Software (2020-09 to 2022-02); Junior Developer at Kiel Data Services (2018-10 to 2020-08).

**Explanation:**

> You are a strong fit for this Python Developer role (overall 76). Your strongest matches are Python, Django, and PostgreSQL, and you also match the nice-to-have skills Docker and Kubernetes; your experience (8.2 years) clearly exceeds the requirement. The main gaps are language and location: you match English but are missing Dutch, and the role is onsite in Eindhoven while you want hybrid/remote. Those location and language mismatches are the most important factors to address before moving forward.

---

## J06

**Posting:** Senior Frontend Engineer at Loomwork (EU, remote, seniority senior).

**Overall score: 89**

- Required skills matched: React, TypeScript, Next.js
- Required skills missing: none
- Nice-to-have matched: Jest
- Nice-to-have missing: Vitest, GraphQL
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 2.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 3 of 3 skills. |
| nice_to_have_skills | 0.33 | 1 of 3 skills. |
| experience | not compared | The posting asks for no minimum. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | remote; the candidate wants remote, hybrid. |
| location | not compared | Remote role. |
| seniority | 0.50 | senior. |

**Candidate:** Frontend developer with about two years of React and TypeScript. Prefers remote, hybrid in Europe; seniority junior, mid. Jobs: Frontend Developer at Studio Lumen (2025-04 to now); Web Development Intern at Pixelhafen (2024-09 to 2025-03).

**Explanation:**

> Overall, you are a strong fit for this role (overall score: 89). Your strongest matches are React, TypeScript, and Next.js, and you meet the language requirement (English) and the remote work preference. Among the nice-to-have skills you match Jest, but Vitest and GraphQL are missing. Also note seniority was only a partial match to the senior level the posting requests.

---

## J07

**Posting:** Lead Frontend Engineer at Copperleaf Energy (London or Manchester, United Kingdom, hybrid, seniority lead).

**Overall score: 43**

- Required skills matched: React, TypeScript
- Required skills missing: Redux, Storybook
- Nice-to-have matched: none
- Nice-to-have missing: Playwright, Cypress
- Languages matched: none; missing (required only): none
- Candidate's years of experience: 2.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.50 | 2 of 4 skills. |
| nice_to_have_skills | 0.00 | 0 of 2 skills. |
| experience | 0.31 | 2.2 of 7+ years. |
| languages | not compared | No required languages. |
| work_mode | 1.00 | hybrid; the candidate wants remote, hybrid. |
| location | not compared | The candidate names a region (Europe); not compared with London or Manchester, United Kingdom. |
| seniority | 0.00 | lead. |

**Candidate:** Frontend developer with about two years of React and TypeScript. Prefers remote, hybrid in Europe; seniority junior, mid. Jobs: Frontend Developer at Studio Lumen (2025-04 to now); Web Development Intern at Pixelhafen (2024-09 to 2025-03).

**Explanation:**

> Your overall fit for this Lead Frontend Engineer role is 43%. Your strongest matches are React and TypeScript, which are both listed as matched. The most important gaps are the required skills Redux and Storybook, and the nice-to-have tools Playwright and Cypress are also missing; additionally your experience (2.2 years) is well below the 7+ years requested. Work mode aligns (hybrid), but seniority does not match the lead level, which further reduces the fit.

---

## J08

**Posting:** Junior Web Developer at Studio Ondergrond (Ghent, Belgium, hybrid, seniority junior).

**Overall score: 85**

- Required skills matched: HTML, CSS, JavaScript
- Required skills missing: Vue.js
- Nice-to-have matched: Tailwind CSS
- Nice-to-have missing: none
- Languages matched: none; missing (required only): none
- Candidate's years of experience: 2.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.75 | 3 of 4 skills. |
| nice_to_have_skills | 1.00 | 1 of 1 skills. |
| experience | not compared | The posting asks for no minimum. |
| languages | not compared | No required languages. |
| work_mode | 1.00 | hybrid; the candidate wants remote, hybrid. |
| location | not compared | The candidate names a region (Europe); not compared with Ghent, Belgium. |
| seniority | 1.00 | junior. |

**Candidate:** Frontend developer with about two years of React and TypeScript. Prefers remote, hybrid in Europe; seniority junior, mid. Jobs: Frontend Developer at Studio Lumen (2025-04 to now); Web Development Intern at Pixelhafen (2024-09 to 2025-03).

**Explanation:**

> You are a strong fit for this Junior Web Developer role (85%). Your strongest matches are HTML, CSS and JavaScript, plus the nice-to-have Tailwind CSS, and your seniority aligns with junior while your work preference includes hybrid. The most important gap is Vue.js, which is listed as a required skill but is missing from your matched skills. You also have about 2.2 years of experience and your work-mode preference (remote, hybrid) matches the posting’s hybrid option.

---

## J09

**Posting:** Senior Mobile Engineer (React Native) at Brightwater Pensions (UK or Ireland, remote, seniority senior).

**Overall score: 57**

- Required skills matched: TypeScript
- Required skills missing: React Native
- Nice-to-have matched: none
- Nice-to-have missing: Swift, Kotlin
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 2.2

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.50 | 1 of 2 skills. |
| nice_to_have_skills | 0.00 | 0 of 2 skills. |
| experience | 0.44 | 2.2 of 5+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | remote; the candidate wants remote, hybrid. |
| location | not compared | Remote role. |
| seniority | 0.50 | senior. |

**Candidate:** Frontend developer with about two years of React and TypeScript. Prefers remote, hybrid in Europe; seniority junior, mid. Jobs: Frontend Developer at Studio Lumen (2025-04 to now); Web Development Intern at Pixelhafen (2024-09 to 2025-03).

**Explanation:**

> You are a moderate fit for this Senior Mobile Engineer role (overall 57). Your strongest matches are TypeScript and English, and your preference for remote/hybrid work fits the remote work_mode. The most important gaps are React Native (missing) and the nice-to-have skills Swift and Kotlin (both missing). You have 2.2 years of experience versus the 5+ years requested, and seniority is only partially met for the senior level.

---

## J10

**Posting:** Data Engineer (Medior) at Quarry Analytics (Rotterdam, Netherlands, onsite, seniority mid).

**Overall score: 86**

- Required skills matched: SQL, Python, Apache Spark, dbt
- Required skills missing: none
- Nice-to-have matched: Airflow, Snowflake, BigQuery
- Nice-to-have missing: Dagster, Kafka
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 6.5

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 4 of 4 skills. |
| nice_to_have_skills | 0.60 | 3 of 5 skills. |
| experience | 1.00 | 6.5 of 2+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 0.00 | onsite; the candidate wants hybrid. |
| location | 1.00 | Rotterdam, Netherlands. |
| seniority | 1.00 | mid. |

**Candidate:** Data engineer with six years of Python and SQL, on Snowflake and Google Cloud. Prefers hybrid in Amsterdam, Utrecht, Rotterdam; seniority mid. Jobs: Data Engineer at Noordzee Retail (2023-01 to now); Data Analyst, then Data Engineer at Polder Analytics (2020-06 to 2022-12).

**Explanation:**

> Your overall fit is strong — overall score 86 indicates a very good match for this Data Engineer (Medior) role. You fully match the required skills SQL, Python, Apache Spark and dbt, and you meet the experience and language requirements (6.5 years experience and English). Among the nice-to-haves you have Airflow, Snowflake and BigQuery, but Dagster and Kafka are missing. The main non-skill gap is work mode: the role is onsite while you want hybrid, although location (Rotterdam, Netherlands) and seniority (mid) align.

---

## J11

**Posting:** Data Platform Engineer at Tidewater Analytics (Amsterdam, Netherlands, hybrid, seniority not stated).

**Overall score: 79**

- Required skills matched: Google Cloud, BigQuery, Python, dbt
- Required skills missing: Google Cloud Run, Google Cloud Pub/Sub
- Nice-to-have matched: Apache Spark
- Nice-to-have missing: Terraform, Pulumi
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 6.5

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.67 | 4 of 6 skills. |
| nice_to_have_skills | 0.33 | 1 of 3 skills. |
| experience | 1.00 | 6.5 of 4+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid. |
| location | 1.00 | Amsterdam, Netherlands. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Data engineer with six years of Python and SQL, on Snowflake and Google Cloud. Prefers hybrid in Amsterdam, Utrecht, Rotterdam; seniority mid. Jobs: Data Engineer at Noordzee Retail (2023-01 to now); Data Analyst, then Data Engineer at Polder Analytics (2020-06 to 2022-12).

**Explanation:**

> You are a strong fit for this role with an overall match of 79 out of 100. Your strongest matches are Google Cloud, BigQuery, Python and dbt, plus Apache Spark as a nice-to-have, and you meet the English language requirement and have 6.5 years of experience. The most important gaps are the missing required skills Google Cloud Run and Google Cloud Pub/Sub. Additional nice-to-have skills missing are Terraform and Pulumi, though work mode (hybrid) and location (Amsterdam, Netherlands) also align.

---

## J12

**Posting:** Data Engineer at Marlowe Retail Group (Brussels, Belgium, hybrid, seniority not stated).

**Overall score: 67**

- Required skills matched: Apache Spark, SQL
- Required skills missing: Azure, Azure Functions, Azure Blob Storage, Databricks
- Nice-to-have matched: dbt
- Nice-to-have missing: none
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 6.5

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.33 | 2 of 6 skills. |
| nice_to_have_skills | 1.00 | 1 of 1 skills. |
| experience | 1.00 | 6.5 of 3+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid. |
| location | 0.00 | Brussels, Belgium. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Data engineer with six years of Python and SQL, on Snowflake and Google Cloud. Prefers hybrid in Amsterdam, Utrecht, Rotterdam; seniority mid. Jobs: Data Engineer at Noordzee Retail (2023-01 to now); Data Analyst, then Data Engineer at Polder Analytics (2020-06 to 2022-12).

**Explanation:**

> Your overall fit for this Data Engineer role is 67. You match well on Apache Spark and SQL, and you also have the nice-to-have skill dbt; your experience (6.5 years) and English language ability are clear strengths, and your preferred work mode matches the hybrid requirement. The most important gaps are the required Azure technologies: Azure, Azure Functions, Azure Blob Storage, and Databricks are missing. Location is another mismatch since the job is in Brussels, Belgium and that is not met by your profile.

---

## J13

**Posting:** Data Analyst at Fjordline Ferries (Oslo, Norway, hybrid, seniority not stated).

**Overall score: 78**

- Required skills matched: SQL, Python
- Required skills missing: Looker
- Nice-to-have matched: none
- Nice-to-have missing: none
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 6.5

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.67 | 2 of 3 skills. |
| nice_to_have_skills | not compared | The posting lists none. |
| experience | 1.00 | 6.5 of 2+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid. |
| location | 0.00 | Oslo, Norway. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Data engineer with six years of Python and SQL, on Snowflake and Google Cloud. Prefers hybrid in Amsterdam, Utrecht, Rotterdam; seniority mid. Jobs: Data Engineer at Noordzee Retail (2023-01 to now); Data Analyst, then Data Engineer at Polder Analytics (2020-06 to 2022-12).

**Explanation:**

> Overall fit is 78, which indicates a solid match for this Data Analyst role. Your strongest matches are SQL and Python, and your language match is English; you also exceed the experience requirement with 6.5 of 2+ years and your preferred work mode is hybrid. The most important gap is the missing required skill Looker. There is also a location mismatch for Oslo, Norway that may affect fit if onsite presence is required.

---

## J14

**Posting:** Data Scientist at Rheinknie Pharma AG (Basel, Switzerland, onsite, seniority not stated).

**Overall score: 63**

- Required skills matched: Python, Pandas, SQL
- Required skills missing: scikit-learn
- Nice-to-have matched: none
- Nice-to-have missing: Tableau, Power BI
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 6.5

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.75 | 3 of 4 skills. |
| nice_to_have_skills | 0.00 | 0 of 2 skills. |
| experience | 1.00 | 6.5 of 2+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 0.00 | onsite; the candidate wants hybrid. |
| location | 0.00 | Basel, Switzerland. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Data engineer with six years of Python and SQL, on Snowflake and Google Cloud. Prefers hybrid in Amsterdam, Utrecht, Rotterdam; seniority mid. Jobs: Data Engineer at Noordzee Retail (2023-01 to now); Data Analyst, then Data Engineer at Polder Analytics (2020-06 to 2022-12).

**Explanation:**

> Overall you are a moderate fit for this Data Scientist role (overall 63). Your strongest matches are Python, Pandas and SQL, plus English, and your 6.5 years of experience exceeds the 2+ year requirement. The most important technical gap is scikit-learn, and you also don’t match the nice-to-have skills Tableau and Power BI. Finally, the role is onsite in Basel, Switzerland while you want hybrid, which is another key mismatch to address.

---

## J15

**Posting:** Junior Softwareentwickler Java at Brandt Logistik GmbH (Hamburg, onsite, seniority junior).

**Overall score: 76**

- Required skills matched: Java, Spring Boot, Git
- Required skills missing: SQL
- Nice-to-have matched: Docker
- Nice-to-have missing: none
- Languages matched: German, English; missing (required only): none
- Candidate's years of experience: 10.3

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.75 | 3 of 4 skills. |
| nice_to_have_skills | 1.00 | 1 of 1 skills. |
| experience | not compared | The posting asks for no minimum. |
| languages | 1.00 | 2 of 2 languages. |
| work_mode | 1.00 | onsite; the candidate wants onsite, hybrid. |
| location | 0.00 | Hamburg. |
| seniority | 0.00 | junior. |

**Candidate:** Java engineer with ten years on payment and logistics backends. Prefers onsite, hybrid in Munich; seniority senior, lead. Jobs: Senior Software Engineer at Brenner Payments (2019-05 to now); Software Engineer at Isar Logistics (2016-08 to 2019-04).

**Explanation:**

> Overall fit for this role is 76%. You strongly match the technical requirements Java, Spring Boot and Git, you have the nice-to-have Docker, and you meet the language requirements German and English; your work-mode preference (onsite, hybrid) includes the onsite requirement. The most important missing skill is SQL. The role is located in Hamburg, which does not match your location in the profile. Also note the posting is for a junior position while your profile shows 10.3 years of experience, which may affect seniority fit.

---

## J16

**Posting:** Backend Engineer, Payments at Ferrous Bank (Germany, remote, seniority not stated).

**Overall score: 89**

- Required skills matched: Spring Boot, PostgreSQL, Kafka
- Required skills missing: none
- Nice-to-have matched: Kotlin, Java
- Nice-to-have missing: none
- Languages matched: German, English; missing (required only): none
- Candidate's years of experience: 10.3

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 3 of 3 skills. |
| nice_to_have_skills | 1.00 | 2 of 2 skills. |
| experience | 1.00 | 10.3 of 4+ years. |
| languages | 1.00 | 2 of 2 languages. |
| work_mode | 0.00 | remote; the candidate wants onsite, hybrid. |
| location | not compared | Remote role. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Java engineer with ten years on payment and logistics backends. Prefers onsite, hybrid in Munich; seniority senior, lead. Jobs: Senior Software Engineer at Brenner Payments (2019-05 to now); Software Engineer at Isar Logistics (2016-08 to 2019-04).

**Explanation:**

> You are a very strong fit for this Backend Engineer, Payments role (overall 89). Your strongest matches are Spring Boot, PostgreSQL, Kafka, plus the nice-to-have skills Kotlin and Java, and you meet the language requirements (German and English) with 10.3 years of experience well above the 4+ year minimum. The main mismatch is work_mode: the role is remote while you want onsite or hybrid. There are no missing required or nice-to-have skills and no missing languages.

---

## J17

**Posting:** Backend Engineer at Lindqvist Freight (Copenhagen, Denmark, hybrid, seniority not stated).

**Overall score: 89**

- Required skills matched: PostgreSQL, Docker, REST APIs
- Required skills missing: none
- Nice-to-have matched: Java, Kotlin, Kafka
- Nice-to-have missing: Scala, RabbitMQ, gRPC
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 10.3

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 1.00 | 3 of 3 skills. |
| nice_to_have_skills | 0.50 | 3 of 6 skills. |
| experience | 1.00 | 10.3 of 3+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants onsite, hybrid. |
| location | 0.00 | Copenhagen, Denmark. |
| seniority | not compared | Not stated on both sides. |

**Candidate:** Java engineer with ten years on payment and logistics backends. Prefers onsite, hybrid in Munich; seniority senior, lead. Jobs: Senior Software Engineer at Brenner Payments (2019-05 to now); Software Engineer at Isar Logistics (2016-08 to 2019-04).

**Explanation:**

> You are a very strong fit for this Backend Engineer role with an overall match of 89, driven by full matches on the required skills and languages and substantial experience. Your strongest matches are PostgreSQL, Docker, and REST APIs (all required), plus Java, Kotlin, and Kafka from the nice-to-have list, and English as the required language; you also have 10.3 years of experience, well above the minimum. The most important gaps are location — Copenhagen, Denmark is listed but you are not located there — and the missing nice-to-have skills Scala, RabbitMQ, and gRPC. Your work-mode preference aligns with the hybrid requirement, so location is the primary practical barrier to address.

---

## J18

**Posting:** Senior .NET Developer at Kestrel Mobility GmbH (Munich, onsite, seniority senior).

**Overall score: 56**

- Required skills matched: REST APIs
- Required skills missing: C#, .NET, Azure, Azure Functions, Azure Kubernetes Service, Azure SQL Database
- Nice-to-have matched: none
- Nice-to-have missing: Azure DevOps, GitHub Actions
- Languages matched: German, English; missing (required only): none
- Candidate's years of experience: 10.3

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.14 | 1 of 7 skills. |
| nice_to_have_skills | 0.00 | 0 of 2 skills. |
| experience | 1.00 | 10.3 of 5+ years. |
| languages | 1.00 | 2 of 2 languages. |
| work_mode | 1.00 | onsite; the candidate wants onsite, hybrid. |
| location | 1.00 | Munich. |
| seniority | 1.00 | senior. |

**Candidate:** Java engineer with ten years on payment and logistics backends. Prefers onsite, hybrid in Munich; seniority senior, lead. Jobs: Senior Software Engineer at Brenner Payments (2019-05 to now); Software Engineer at Isar Logistics (2016-08 to 2019-04).

**Explanation:**

> You are a moderate fit for this role (56%). Your strongest matches are REST APIs, your 10.3 years of experience which exceeds the 5+ year requirement, and the language matches German and English; your preferred work mode (onsite, hybrid) also aligns with the onsite requirement and the role is in Munich at senior level. The most important gaps are missing required skills: C#, .NET, Azure, Azure Functions, Azure Kubernetes Service, and Azure SQL Database. You also don't match the nice-to-have skills Azure DevOps and GitHub Actions.

---

## J19

**Posting:** Principal Engineer, Search at Arandela Marketplace (Madrid, Spain, onsite, seniority principal).

**Overall score: 72**

- Required skills matched: Java, Kafka
- Required skills missing: Elasticsearch
- Nice-to-have matched: none
- Nice-to-have missing: none
- Languages matched: none; missing (required only): none
- Candidate's years of experience: 10.3

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.67 | 2 of 3 skills. |
| nice_to_have_skills | not compared | The posting lists none. |
| experience | 1.00 | 10.3 of 10+ years. |
| languages | not compared | No required languages. |
| work_mode | 1.00 | onsite; the candidate wants onsite, hybrid. |
| location | 0.00 | Madrid, Spain. |
| seniority | 0.50 | principal. |

**Candidate:** Java engineer with ten years on payment and logistics backends. Prefers onsite, hybrid in Munich; seniority senior, lead. Jobs: Senior Software Engineer at Brenner Payments (2019-05 to now); Software Engineer at Isar Logistics (2016-08 to 2019-04).

**Explanation:**

> You are a strong fit overall (72%) for this Principal Engineer, Search role. Your strongest matches are Java and Kafka, and your 10.3 years of experience meets the posting’s 10+ year requirement; your preferred work_mode (onsite, hybrid) also aligns with the onsite requirement. The most important gap is the missing required skill Elasticsearch. Location is another key mismatch because the role is in Madrid, Spain, and your seniority aligns only partially with the principal level.

---

## J20

**Posting:** Senior Machine Learning Engineer at Lindenhof Legal Tech (Utrecht, Netherlands, hybrid, seniority senior).

**Overall score: 60**

- Required skills matched: Python
- Required skills missing: Machine learning, PyTorch, LLMs, FastAPI, pgvector
- Nice-to-have matched: none
- Nice-to-have missing: none
- Languages matched: English; missing (required only): none
- Candidate's years of experience: 6.5

| Dimension | Score | Detail |
|---|---|---|
| required_skills | 0.17 | 1 of 6 skills. |
| nice_to_have_skills | not compared | The posting lists none. |
| experience | 1.00 | 6.5 of 5+ years. |
| languages | 1.00 | 1 of 1 languages. |
| work_mode | 1.00 | hybrid; the candidate wants hybrid. |
| location | 1.00 | Utrecht, Netherlands. |
| seniority | 0.50 | senior. |

**Candidate:** Data engineer with six years of Python and SQL, on Snowflake and Google Cloud. Prefers hybrid in Amsterdam, Utrecht, Rotterdam; seniority mid. Jobs: Data Engineer at Noordzee Retail (2023-01 to now); Data Analyst, then Data Engineer at Polder Analytics (2020-06 to 2022-12).

**Explanation:**

> Your overall fit for this role is 60%. Your strongest matches are Python, fluent English, 6.5 years of experience (exceeding the 5+ year requirement), and alignment with the hybrid work mode and Utrecht location. The most important gaps are Machine learning, PyTorch, LLMs, FastAPI, and pgvector, which are listed as missing. The posting-level seniority is senior and your profile partially matches that requirement.
