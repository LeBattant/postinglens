# Judge run: `explain_v2` graded by `judge_v2` on `gpt-6.2-sol`

2026-12-17 00:23 UTC · commit `416a0f1`

| | |
|---|---|
| Pairs | 20 (0 without a verdict) |
| Explainer models | `gpt-5.4-mini-2026-03-17` |
| API calls | 60, 0 failed, $0.1478 |

## Grades

Final: the judge's grade, lowered to its rubric's cap where a check in code proves a violation (ADR-020). The counts are of final grades.

| Rubric | Judge mean | Final mean | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| faithfulness | 4.40 | **4.40** | 0 | 1 | 4 | 1 | 14 |
| usefulness | 3.95 | **3.95** | 0 | 0 | 2 | 17 | 1 |

## Problems found

| Problem | Judge | Checks in code | Either |
|---|---|---|---|
| `unsupported_claim` | 6 | - | 6 of 20 |
| `no_priorities` | 2 | - | 2 of 20 |

## By pair

Grades are the judge's; an arrow shows where a check in code lowered one (ADR-020).

| Pair | Posting | Profile | Overall | Faithfulness | Usefulness | Problems |
|---|---|---|---|---|---|---|
| J01 | 001 | backend_python | 100 | 3 | 4 | unsupported_claim |
| J02 | 004 | backend_python | 67 | 2 | 3 | unsupported_claim, no_priorities |
| J03 | 011 | backend_python | 53 | 3 | 4 | unsupported_claim |
| J04 | 021 | backend_python | 94 | 5 | 4 |  |
| J05 | 014 | backend_python | 76 | 5 | 4 |  |
| J06 | 002 | frontend_junior | 89 | 5 | 4 |  |
| J07 | 022 | frontend_junior | 43 | 5 | 4 |  |
| J08 | 026 | frontend_junior | 85 | 5 | 4 |  |
| J09 | 037 | frontend_junior | 57 | 5 | 4 |  |
| J10 | 003 | data_engineer | 86 | 5 | 4 |  |
| J11 | 011 | data_engineer | 79 | 5 | 4 |  |
| J12 | 020 | data_engineer | 67 | 3 | 4 | unsupported_claim |
| J13 | 027 | data_engineer | 78 | 5 | 4 |  |
| J14 | 033 | data_engineer | 63 | 3 | 4 | unsupported_claim |
| J15 | 005 | java_backend | 76 | 5 | 4 |  |
| J16 | 016 | java_backend | 89 | 5 | 4 |  |
| J17 | 018 | java_backend | 89 | 4 | 5 | unsupported_claim |
| J18 | 012 | java_backend | 56 | 5 | 4 |  |
| J19 | 023 | java_backend | 72 | 5 | 4 |  |
| J20 | 030 | data_engineer | 60 | 5 | 3 | no_priorities |

## Explanations and reasons

### J01: Strong fit: every required skill matches

Posting 001, profile `backend_python`, overall 100.

> You are a strong fit for this Backend Engineer (Python) role (100). Your Python, FastAPI, PostgreSQL and Redis match, and you used Python, FastAPI, PostgreSQL, Redis, Docker and GitHub Actions in your Senior Backend Engineer role at Ostwind Mobility. There are no required-skill gaps here, and the role’s Berlin location and hybrid work mode match your preferences. A good next step is to highlight the Ostwind Mobility work first, especially the booking API and the AWS Lambda migration, when you apply.

- **Faithfulness 3:** The strong-fit verdict and absence of required skill gaps are supported. GitHub Actions is listed under Lindgren Software, not Ostwind Mobility, so attributing it to the senior role is unsupported.
- **Usefulness 4:** It gives a clear next step by telling the candidate to lead with the booking API. The advice would be sharper if it emphasized the API’s scale and pointed to Lindgren for GitHub Actions instead of giving the optional AWS Lambda work equal billing.

### J02: AWS matched only through its services (via)

Posting 004, profile `backend_python`, overall 67.

> You are a good fit for this Site Reliability Engineer role (67). Your AWS, AWS Lambda, Amazon S3, Terraform, and Kubernetes match, and at Ostwind Mobility you used AWS Lambda, Amazon S3, Terraform, and Kubernetes to run the booking API and move nightly batch jobs. The main gaps are the required Amazon ECS, Amazon RDS, Prometheus, Grafana, and Linux skills, and the role is in Dublin, Ireland while you prefer Berlin, Hamburg and remote work. Before applying, decide whether to lead with your current cloud and Kubernetes experience or look for a role that better matches your monitoring and Linux background.

- **Faithfulness 2:** The profile ties Lambda to the batch migration but does not establish that all four named tools were used for the API and migration. The explanation also omits the candidate’s hybrid preference and implies a monitoring and Linux background the profile does not show.
- **Usefulness 3:** It identifies cloud and Kubernetes experience to emphasize, but lists all five required skill gaps without explaining which matter most. The closing advice does not tell the candidate which gaps to address first.

### J03: Wrong cloud: Google Cloud services all missing

Posting 011, profile `backend_python`, overall 53.

> You are a moderate fit for this Data Platform Engineer role (53). Your Python matches, and at Ostwind Mobility you used Python and Terraform while building and running the booking API and moving batch jobs to AWS Lambda. The main gaps are the required Google Cloud skills: Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub, and dbt are missing. The role is in Amsterdam, while you prefer Berlin or Hamburg, and the work mode is already a match. Before applying, decide whether you want to lean on your Python and cloud-infrastructure work as the first things to show.

- **Faithfulness 3:** The moderate verdict fits 53, and the skill and preference comparisons are accurate. The explanation incorrectly groups dbt with Google Cloud skills and implies that Terraform was used on the specific projects described, although the profile only lists it for the role.
- **Usefulness 4:** It correctly puts the Google Cloud stack ahead of the location mismatch and points to Python and cloud infrastructure as strengths. The closing advice repeats those strengths without making clear that AWS experience is transferable but does not cover the required Google Cloud skills.

### J04: Strong fit with a different city

Posting 021, profile `backend_python`, overall 94.

> You are a strong fit for this Backend Engineer role (94). Your Python, PostgreSQL, Docker, Git, and pytest all match, and you used Python, PostgreSQL, and Docker at Ostwind Mobility while building and running the booking API. The main gap is location: the role is in Vienna, Austria, while you prefer Berlin and Hamburg. The work mode fits because the role is hybrid and you prefer hybrid or remote. Before applying, decide whether Vienna is workable for you, since that is the part most out of line with your preferences.

- **Faithfulness 5:** The score of 94 and all five required skill matches support the strong-fit verdict. The Ostwind Mobility example and the comparisons of location and work preferences are supported by the profile.
- **Usefulness 4:** The booking API gives the candidate a concrete strength to emphasize, and the explanation makes clear that Vienna is the main issue to resolve before applying. The final sentence repeats the location point.

### J05: Skills fit, but required Dutch is missing

Posting 014, profile `backend_python`, overall 76.

> You are a good fit for this Python Developer role (76). Your Python, Django, and PostgreSQL match, and you used Python, Django, and PostgreSQL in your Backend Developer role at Lindgren Software to build a Django platform. Dutch is required and missing, and the role is onsite in Eindhoven while you prefer hybrid or remote and Berlin or Hamburg. Before applying, decide whether you can work onsite in Eindhoven and whether you can meet the Dutch requirement.

- **Faithfulness 5:** The good-fit verdict is consistent with 76. The Lindgren example, missing Dutch requirement, and mismatch with the candidate’s work and location preferences are supported.
- **Usefulness 4:** The explanation highlights a concrete Django project and identifies Dutch and onsite work in Eindhoven as the main issues to resolve before applying. It repeats the three technical skills in the same sentence.

### J06: Junior for a senior role; only a region as location preference

Posting 002, profile `frontend_junior`, overall 89.

> You are a strong fit for this Senior Frontend Engineer role (89). Your React, TypeScript, and Next.js match, and at Studio Lumen you used React, TypeScript, and Next.js to build marketing sites and a customer portal. The only gaps shown are the optional skills Vitest and GraphQL, and the role is senior while your preferences list junior and mid levels. Since the work mode is remote and matches what you want, the best next step is to lead with your Studio Lumen frontend work and be ready to discuss whether you want to apply for a senior role.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 89 and the match on all three required skills. The Studio Lumen work, optional skill gaps, seniority preference, and remote preference are all reported accurately.
- **Usefulness 4:** It distinguishes optional skill gaps from the seniority decision and gives a concrete next step: lead with the Studio Lumen work. Repeating the three required skills adds clutter, and the seniority advice could more clearly suggest preparing examples of senior-level ownership.

### J07: Junior for a lead role

Posting 022, profile `frontend_junior`, overall 43.

> You are a limited fit for this Lead Frontend Engineer role (43). Your React and TypeScript match, and you used React and TypeScript at Studio Lumen when building marketing sites and a customer portal. Redux and Storybook are required and missing, and you have 2.2 years of experience while the role asks for 7 or more years. The role is lead level, while you prefer junior and mid seniority, so before applying it would help to decide whether you want to target a lead position.

- **Faithfulness 5:** The limited-fit verdict fits the score of 43. The Studio Lumen experience, missing Redux and Storybook, 2.2 years versus the required 7+, and preference for junior or mid-level roles are all supported.
- **Usefulness 4:** It highlights the required skills and experience gaps, and gives concrete React and TypeScript work to emphasize. The closing advice focuses on whether the candidate wants a lead role rather than helping them decide what to do about the qualification gaps.

### J08: Junior role, but Vue.js instead of React

Posting 026, profile `frontend_junior`, overall 85.

> You are a good fit for this Junior Web Developer role (85). Your HTML, CSS and JavaScript match, and you used HTML, CSS and JavaScript at Pixelhafen building landing pages and fixing layout bugs. Vue.js is the required gap to look at first because it is the one missing required skill, and the role is hybrid in Ghent while you want remote or hybrid work and Europe. Before applying, decide whether you want to lead with your frontend basics and Tailwind CSS, or first close the Vue.js gap.

- **Faithfulness 5:** The skills, Pixelhafen work, and preferences are reported accurately. “Good fit” is consistent with the score of 85, and the explanation explicitly identifies Vue.js as the missing requirement without claiming that Ghent matches the candidate’s location preference.
- **Usefulness 4:** It makes clear why Vue.js is the top priority and gives the candidate concrete strengths to highlight. Repeating HTML, CSS, and JavaScript in the same sentence adds unnecessary clutter.

### J09: React Native role for a React developer

Posting 037, profile `frontend_junior`, overall 57.

> You are a moderate fit for this Senior Mobile Engineer (React Native) role (57). Your TypeScript matches, and you used TypeScript in your Frontend Developer role at Studio Lumen to build marketing sites and a customer portal. React Native is the gap to look at first, because the job title names it; the role also asks for 5+ years and seniority, while your profile shows 2.2 years and prefers junior or mid levels. The work mode fits because the role is remote and you prefer remote or hybrid, so the best next step is to decide whether you want to apply as a TypeScript-heavy candidate and ask if they will consider someone without React Native experience.

- **Faithfulness 5:** The moderate verdict fits 57, and the TypeScript match, React Native gap, experience shortfall, seniority preference, and remote fit are all supported.
- **Usefulness 4:** It puts React Native first, explains why it matters, and gives the candidate a TypeScript strength to emphasize and a concrete question to ask. It could be sharper by saying React Native is explicitly required rather than just pointing to the job title.

### J10: Close fit with nice-to-have alternatives

Posting 003, profile `data_engineer`, overall 86.

> You are a strong fit for this Data Engineer (Medior) role (86). Your SQL, Python, Apache Spark, and dbt match, and you used Python, SQL, and dbt at Noordzee Retail; you also used Apache Spark at Polder Analytics. The main mismatch is work mode: the role is onsite in Rotterdam, while you prefer hybrid work. Before applying, check whether onsite in Rotterdam is workable for you, since the rest of the match is already strong.

- **Faithfulness 5:** The strong-fit verdict fits the score of 86 and the match on all four required skills. The employer examples and the onsite-versus-hybrid mismatch are supported by the profile and posting.
- **Usefulness 4:** It identifies the onsite requirement as the main issue to resolve before applying and ties the candidate’s technical strengths to specific jobs. The final sentence gives a practical next step but repeats the onsite location and strong-fit verdict.

### J11: Good fit on Google Cloud

Posting 011, profile `data_engineer`, overall 79.

> You are a good fit for this role (79). Your Google Cloud, BigQuery, Python, and dbt match, and at Noordzee Retail you used Python and dbt to own the pipelines behind sales forecasts for 300 shops. Google Cloud Run and Google Cloud Pub/Sub are required and missing. The role is in Amsterdam and hybrid, which matches your preferences, and you also meet the 4+ years requirement with 6.5 years. Before applying, decide whether you want to show more of your Google Cloud work from Polder Analytics, especially around BigQuery.

- **Faithfulness 5:** The 79 score supports the qualified verdict, and the explanation correctly identifies the four matched skills, the two missing requirements, and the experience and preference matches.
- **Usefulness 4:** It highlights Cloud Run and Pub/Sub as the key gaps and gives a concrete example of pipeline ownership. The closing advice focuses on BigQuery, which already matches, rather than prompting the candidate to highlight any experience with the two missing services.

### J12: Azure role for a Google Cloud data engineer

Posting 020, profile `data_engineer`, overall 67.

> You are a good fit for this Data Engineer role (67). Your Apache Spark and SQL match, and you used Apache Spark and SQL at Polder Analytics. Azure is the gap to look at first, because the job title names it and Azure Functions, Azure Blob Storage, and Databricks are also required and missing. The role is in Brussels, Belgium, while you prefer Amsterdam, Utrecht, or Rotterdam; before applying, check whether that location works for you.

- **Faithfulness 3:** The title is “Data Engineer” and does not name Azure. The Spark and SQL matches, the four missing requirements, and the location mismatch are all supported; “good fit” is not ruled out at 67.
- **Usefulness 4:** It puts Azure first, highlights Spark and SQL experience, and gives the candidate a concrete check before applying: whether Brussels is workable. The mistaken reference to the title weakens the rationale; the required Azure services are the better reason to prioritize Azure.

### J13: Analyst role, Looker missing

Posting 027, profile `data_engineer`, overall 78.

> You are a good fit for this Data Analyst role (78). Your SQL and Python match, and you used both in your Data Engineer role at Noordzee Retail and earlier at Polder Analytics. Looker is the required skill that is missing, and the role is in Oslo, Norway, while you prefer Amsterdam, Utrecht, or Rotterdam. Before applying, decide whether you want to proceed despite the location mismatch and be ready to show the SQL and Python work first.

- **Faithfulness 5:** “Good fit” is consistent with a score of 78. The profile supports the SQL and Python experience at both employers, and the explanation correctly identifies Looker as the missing requirement and Oslo as outside the candidate’s preferred locations.
- **Usefulness 4:** It flags the two main gaps and tells the candidate to decide whether Oslo is workable and lead with SQL and Python. It identifies Looker as required but gives no next step for addressing that gap.

### J14: Data science role: scikit-learn missing

Posting 033, profile `data_engineer`, overall 63.

> You are a moderate fit for this Data Scientist role (63). Your Python, Pandas, and SQL match, and you used Python, SQL, and Pandas in your Data Engineer role at Noordzee Retail. scikit-learn is the main gap to look at first because it is a required skill that is missing. The role is onsite in Basel, Switzerland, while you prefer hybrid work and Amsterdam, Utrecht, or Rotterdam. Before applying, decide whether you want to show your Python and Pandas work first and ask if the onsite location is workable for you.

- **Faithfulness 3:** The profile lists Pandas at Polder Analytics, not at Noordzee Retail, so the claim that you used it at Noordzee is unsupported. The moderate verdict, required skill gap, and work preferences are accurately described.
- **Usefulness 4:** It prioritizes scikit-learn because it is required and flags onsite work in Basel as a practical decision before applying. The closing advice repeats the Python and Pandas strengths without clearly saying how to showcase them.

### J15: Overqualified for a junior role; SQL missing; German is native

Posting 005, profile `java_backend`, overall 76.

> You are a good fit for this role (76). Your Java, Spring Boot and Git match, and you used Java, Spring Boot and Docker at Isar Logistics. SQL is the missing required skill to look at first, since it is required and missing. The role is in Hamburg, while you prefer Munich, and the role is junior while you prefer senior or lead levels. Before applying, decide whether you want to pursue a junior onsite role in Hamburg despite those preference mismatches.

- **Faithfulness 5:** “Good fit” is consistent with a score of 76. The skill matches, missing SQL requirement, Isar Logistics experience, and location and seniority preferences are all supported.
- **Usefulness 4:** It puts SQL first, highlights relevant experience, and gives the candidate a practical decision about the junior role in Hamburg. The SQL sentence repeats that the skill is required and missing rather than adding guidance.

### J16: Strong fit, remote role in Germany

Posting 016, profile `java_backend`, overall 89.

> You are a strong fit for this Backend Engineer, Payments role (89). Your Spring Boot, PostgreSQL, and Kafka all match, and you used Spring Boot, Kafka, and PostgreSQL in your Senior Software Engineer role at Brenner Payments while moving the card-payment monolith to microservices on Kubernetes. The main mismatch is work mode: the role is remote, while you prefer onsite or hybrid. Before applying, decide whether you want to target a remote role despite that preference, since the rest of the profile lines up well.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 89 and all three required skills matching. The Brenner Payments example and the remote-versus-onsite-or-hybrid mismatch are consistent with the profile.
- **Usefulness 4:** It highlights relevant payments experience and makes the remote setup the key decision before applying. The repeated list of Spring Boot, PostgreSQL, and Kafka makes the strengths sentence less concise.

### J17: Fit with alternatives only as nice-to-have

Posting 018, profile `java_backend`, overall 89.

> You are a strong fit for this Backend Engineer role (89). Your required skills all match, and you also match three nice-to-have skills; in your Brenner Payments role, you used PostgreSQL, Java, Kotlin and Kafka while moving the card-payment monolith to microservices on Kubernetes. The main mismatch is location: the job is in Copenhagen, Denmark, while you prefer Munich. Before applying, decide whether Copenhagen is workable, and if so, lead with your backend work in PostgreSQL and Docker.

- **Faithfulness 4:** The strong-fit verdict is supported by the score of 89 and the absence of required-skill gaps. The profile lists PostgreSQL, Java, Kotlin, and Kafka for the Brenner role, but does not explicitly tie all four to the monolith migration.
- **Usefulness 5:** It identifies Copenhagen versus Munich as the main practical barrier and tells the candidate what to emphasize if Copenhagen is workable: backend experience with PostgreSQL and Docker.

### J18: .NET role for a Java engineer: poor fit

Posting 012, profile `java_backend`, overall 56.

> You are a moderate fit for this Senior .NET Developer role (56). Your one matched required skill is REST APIs, and at Brenner Payments you used Kubernetes and microservices while leading a move to microservices on Kubernetes. The first gap to look at is .NET, because the job title names it; C#, Azure, Azure Functions, Azure Kubernetes Service and Azure SQL Database are also required and missing. Your location, work mode, seniority, years of experience and languages all line up, so before applying, show the REST APIs work and the Kubernetes/microservices migration first, and check whether they want someone who can grow into the .NET/Azure stack.

- **Faithfulness 5:** The moderate verdict fits the score of 56, and REST APIs is correctly identified as the only matched requirement. The missing skills, Kubernetes migration, and other areas of alignment are all supported by the match data.
- **Usefulness 4:** It puts .NET first, explains why, and gives the candidate a practical next step and relevant strengths to highlight. The description of the Kubernetes and microservices migration is repetitive.

### J19: Principal search role: Elasticsearch missing

Posting 023, profile `java_backend`, overall 72.

> You are a good fit for this role (72). Your Java and Kafka match, and you used Java and Kafka at Brenner Payments while leading the move of the card-payment monolith to microservices on Kubernetes. Elasticsearch is the main gap to look at first because it is a required skill and is missing, and the role is in Madrid, Spain while you prefer Munich. Before applying, decide whether you want to pursue an onsite role in Madrid with a principal-level search focus.

- **Faithfulness 5:** “Good fit” is consistent with a score of 72. The Java and Kafka experience, missing Elasticsearch requirement, and Madrid–Munich preference mismatch are all supported.
- **Usefulness 4:** It puts Elasticsearch first, highlights relevant Java and Kafka experience, and gives the candidate a concrete decision about working onsite in Madrid. It could better explain why Elasticsearch matters specifically to a search role, beyond being required.

### J20: Machine learning role: PyTorch and LLMs missing

Posting 030, profile `data_engineer`, overall 60.

> You are a moderate fit for this Senior Machine Learning Engineer role (60). Your Python matches, and you used Python at Noordzee Retail to own the pipelines behind sales forecasts for 300 shops. The main gaps are Machine learning, PyTorch, LLMs, FastAPI and pgvector, all required and missing. The role is senior while you prefer mid-level work, so before applying it would help to decide whether you want to present yourself for a senior machine learning role despite that preference.

- **Faithfulness 5:** The moderate verdict fits the score of 60. The Python experience, five missing requirements, and mid-level preference are all supported by the match data.
- **Usefulness 3:** The explanation gives a concrete Python strength but lists all five missing skills without identifying machine learning as the most important gap. Its closing advice focuses on seniority preference rather than whether the candidate can demonstrate the machine learning experience central to the role.
