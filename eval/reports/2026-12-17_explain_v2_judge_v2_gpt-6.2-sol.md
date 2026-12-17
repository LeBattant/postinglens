# Judge run: `explain_v2` graded by `judge_v2` on `gpt-6.2-sol`

2026-12-17 00:07 UTC · commit `a3b2fdb`

| | |
|---|---|
| Pairs | 20 (0 without a verdict) |
| Explainer models | `gpt-5.4-mini-2026-03-17` |
| API calls | 60, 0 failed, $0.1412 |

## Grades

Final: the judge's grade, lowered to its rubric's cap where a check in code proves a violation (ADR-020). The counts are of final grades.

| Rubric | Judge mean | Final mean | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| faithfulness | 3.80 | **3.80** | 0 | 0 | 10 | 4 | 6 |
| usefulness | 4.05 | **4.05** | 0 | 0 | 0 | 19 | 1 |

## Problems found

| Problem | Judge | Checks in code | Either |
|---|---|---|---|
| `unsupported_claim` | 13 | - | 13 of 20 |
| `verdict_mismatch` | 1 | 0 | 1 of 20 |
| `scoring_gap_as_fact` | 1 | - | 1 of 20 |

## By pair

Grades are the judge's; an arrow shows where a check in code lowered one (ADR-020).

| Pair | Posting | Profile | Overall | Faithfulness | Usefulness | Problems |
|---|---|---|---|---|---|---|
| J01 | 001 | backend_python | 100 | 5 | 4 |  |
| J02 | 004 | backend_python | 67 | 3 | 4 | unsupported_claim |
| J03 | 011 | backend_python | 53 | 5 | 4 |  |
| J04 | 021 | backend_python | 94 | 3 | 4 | unsupported_claim |
| J05 | 014 | backend_python | 76 | 5 | 4 |  |
| J06 | 002 | frontend_junior | 89 | 5 | 4 |  |
| J07 | 022 | frontend_junior | 43 | 4 | 4 | unsupported_claim |
| J08 | 026 | frontend_junior | 85 | 3 | 4 | unsupported_claim, scoring_gap_as_fact |
| J09 | 037 | frontend_junior | 57 | 5 | 4 |  |
| J10 | 003 | data_engineer | 86 | 3 | 4 | unsupported_claim |
| J11 | 011 | data_engineer | 79 | 4 | 4 | unsupported_claim |
| J12 | 020 | data_engineer | 67 | 3 | 4 | verdict_mismatch |
| J13 | 027 | data_engineer | 78 | 4 | 4 | unsupported_claim |
| J14 | 033 | data_engineer | 63 | 3 | 4 | unsupported_claim |
| J15 | 005 | java_backend | 76 | 3 | 4 | unsupported_claim |
| J16 | 016 | java_backend | 89 | 5 | 5 |  |
| J17 | 018 | java_backend | 89 | 3 | 4 | unsupported_claim |
| J18 | 012 | java_backend | 56 | 3 | 4 | unsupported_claim |
| J19 | 023 | java_backend | 72 | 3 | 4 | unsupported_claim |
| J20 | 030 | data_engineer | 60 | 4 | 4 | unsupported_claim |

## Explanations and reasons

### J01: Strong fit: every required skill matches

Posting 001, profile `backend_python`, overall 100.

> You are a strong fit for this Backend Engineer (Python) role (100). Your Python, FastAPI, PostgreSQL, Redis, Docker, and GitHub Actions all match, and your experience building the booking API at Ostwind Mobility and setting up CI pipelines at Lindgren Software shows them in use. There is no required-skill gap, and your Kubernetes experience also covers the nice-to-have. The role is hybrid in Berlin, which matches your preferred location and work mode, so you should lead with your backend platform work and the booking API scale in your application.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 100 and the absence of required skill gaps. The profile supports the skills, work examples, Kubernetes experience, and Berlin hybrid preference.
- **Usefulness 4:** It makes clear there are no required skill gaps and gives concrete advice to lead with the booking API’s scale. The final sentence awkwardly uses the Berlin hybrid match to justify that advice, when the API’s relevance to the backend role is the better reason.

### J02: AWS matched only through its services (via)

Posting 004, profile `backend_python`, overall 67.

> You are a good fit for this Site Reliability Engineer role (67). Your AWS, AWS Lambda, Amazon S3, Terraform, and Kubernetes match, and your work on the booking API plus moving nightly batch jobs to AWS Lambda shows those skills in use. The biggest gap is Amazon ECS, because it is a core AWS service in the role and several of the other missing skills are also part of the same operations stack; Amazon RDS, Prometheus, Grafana, and Linux are missing too. The role is in Dublin, Ireland, while you prefer Berlin and Hamburg. Before applying, put your AWS and Kubernetes work first, and check whether they would still consider you without Amazon ECS, Amazon RDS, Prometheus, Grafana, and Linux experience.

- **Faithfulness 3:** The skill matches and Dublin preference mismatch are accurate, though the AWS match comes through Amazon S3. The posting lists ECS as required but does not establish that it is more central than the other missing requirements.
- **Usefulness 4:** The explanation tells the candidate what to emphasize and flags Dublin as a practical consideration. It singles out ECS without a clear reason to prioritize it over the other required skills, then repeats the full list of gaps.

### J03: Wrong cloud: Google Cloud services all missing

Posting 011, profile `backend_python`, overall 53.

> You are a moderate fit for this Data Platform Engineer role (53). Your Python matches, and your work on the booking API at Ostwind Mobility shows you using it on a live, high-traffic system; Terraform also matches as a nice-to-have. The biggest gap is Google Cloud, because it sits at the core of the role’s platform stack, and Google Cloud Run, BigQuery, Google Cloud Pub/Sub, and dbt are also missing. The role is in Amsterdam, while you prefer Berlin or Hamburg, so that is a practical location mismatch. Before applying, put your Python, Terraform, and platform-building experience first, and check whether they expect hands-on Google Cloud experience from day one.

- **Faithfulness 5:** The moderate verdict fits 53, and the Python and Terraform matches, production API example, and missing skills are supported. The Amsterdam mismatch accurately reflects the candidate’s stated location preferences.
- **Usefulness 4:** It explains why Google Cloud is the biggest gap and gives a concrete question to ask before applying. The final sentence repeats Python and Terraform rather than using that space to highlight another strength, such as exceeding the experience requirement.

### J04: Strong fit with a different city

Posting 021, profile `backend_python`, overall 94.

> You are a strong fit for this Backend Engineer role (94). Your Python, PostgreSQL, Docker, Git, and pytest all match, and your work on the booking API at Ostwind Mobility shows these skills in a production backend role. The main mismatch is location: the job is in Vienna, Austria, while you prefer Berlin and Hamburg; your preferred work mode of hybrid does match the role's hybrid setup. Before applying, put your backend experience with Python, PostgreSQL, and Docker first, and check whether they expect you to be based in Vienna.

- **Faithfulness 3:** The strong-fit verdict, skill matches, and location mismatch are supported. But the booking API example implies that the Ostwind role demonstrates all five skills, when the profile does not document Git or pytest in that role.
- **Usefulness 4:** It identifies Vienna as the main practical barrier and gives the candidate a concrete question to ask before applying. It also names the backend strengths to lead with, though it could make that advice more specific by pointing to the API’s scale.

### J05: Skills fit, but required Dutch is missing

Posting 014, profile `backend_python`, overall 76.

> You are a good fit for this Python Developer role (76). Your Python, Django, and PostgreSQL match, and your work on a Django platform for insurance brokers shows those skills in use. The biggest gap is Dutch, because it is a required language; English is matched, but Dutch is still missing. The role is onsite in Eindhoven, while you prefer hybrid or remote work and Berlin or Hamburg. Before applying, check whether they can make an exception on Dutch or whether they would still consider you for an English-speaking onsite role.

- **Faithfulness 5:** The 76 supports the qualified verdict of a good fit, and the insurance platform role lists all three required skills. The language match and the onsite Eindhoven mismatch are reported accurately.
- **Usefulness 4:** It identifies required Dutch as the biggest gap and gives a concrete project to emphasize. The final sentence asks about Dutch flexibility twice instead of helping the candidate assess whether onsite work in Eindhoven is workable.

### J06: Junior for a senior role; only a region as location preference

Posting 002, profile `frontend_junior`, overall 89.

> You are a strong fit for this Senior Frontend Engineer role (89). Your React, TypeScript, and Next.js all match, and your work at Studio Lumen building marketing sites and a customer portal shows them in use; English also matches, and the role is remote like your preference. The main gap is seniority: the role is senior, while you prefer junior or mid roles. Before applying, put React, TypeScript, Next.js, and the portal work first, and note that Jest is your matched nice-to-have while Vitest and GraphQL are still missing.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 89 and the absence of missing required skills. The explanation accurately describes the candidate’s Studio Lumen experience, language and remote-work matches, seniority preferences, and optional skills.
- **Usefulness 4:** It identifies seniority as the main gap and gives concrete advice to lead with the required technologies and portal work. Repeating the full technology list makes the advice slightly less concise.

### J07: Junior for a lead role

Posting 022, profile `frontend_junior`, overall 43.

> You are a limited fit for this Lead Frontend Engineer role (43). Your React and TypeScript match, and your work at Studio Lumen building marketing sites and a customer portal shows them in use. The biggest gap is Redux, since it is one of the core required frontend skills for this role; Storybook is also missing. The role is lead level and asks for 7 or more years, while you have 2.2 years and prefer junior or mid roles, so I would put your React and TypeScript experience first if you apply and confirm whether they would consider someone at your level.

- **Faithfulness 4:** The limited-fit verdict fits the score of 43, and the explanation correctly reports the skills, project work, and experience gap. The data does not establish that Redux matters more than Storybook or the lead-level experience shortfall.
- **Usefulness 4:** It distinguishes required skill gaps from the candidate’s strengths and gives practical advice on what to emphasize and what to ask the employer. Singling out Redux as the biggest gap is less helpful than treating the seven-year requirement as a potential hiring barrier.

### J08: Junior role, but Vue.js instead of React

Posting 026, profile `frontend_junior`, overall 85.

> You are a good fit for this Junior Web Developer role (85). Your HTML, CSS, and JavaScript match, and your internship building landing pages and fixing layout bugs shows those skills in use; Tailwind CSS is also a nice-to-have match from your frontend work. The main gap is Vue.js, which is the one missing required skill and the framework the role still asks for. Your work mode and location preferences fit this role, so before applying, put your strongest frontend projects first and be ready to discuss how quickly you can pick up Vue.js.

- **Faithfulness 3:** The skills, internship examples, and hybrid preference are supported, and Vue.js is correctly identified as the only missing requirement. The claim that the location preference fits is unsupported: Europe was not compared with Ghent.
- **Usefulness 4:** It prioritizes Vue.js and gives the candidate concrete frontend work to highlight. The location claim could make the candidate overlook whether they can work on-site in Ghent.

### J09: React Native role for a React developer

Posting 037, profile `frontend_junior`, overall 57.

> You are a moderate fit for this Senior Mobile Engineer (React Native) role (57). Your TypeScript matches, and your work on a customer portal and marketing sites shows you have recent frontend experience. The biggest gap is React Native, because it is the core skill named in the title; Swift and Kotlin are also missing. The role is senior, while you prefer junior or mid-level roles. Before applying, put your TypeScript and React frontend work first and find out whether they would consider someone without React Native experience.

- **Faithfulness 5:** A moderate fit is consistent with the score of 57. The TypeScript match, frontend projects, missing skills, and junior or mid-level preferences are all supported by the match data.
- **Usefulness 4:** It explains why React Native is the main gap and gives practical advice on what to highlight and ask before applying. It mentions seniority preferences but omits the more concrete barrier of having 2.2 years of experience against the five-year minimum.

### J10: Close fit with nice-to-have alternatives

Posting 003, profile `data_engineer`, overall 86.

> You are a strong fit for this Data Engineer (Medior) role (86). Your SQL, Python, Apache Spark, and dbt all match, and your work on the pipelines behind sales forecasts at Noordzee Retail shows them in use. The main mismatch is work mode: the role is onsite, while you want hybrid. Before applying, make sure you are comfortable with onsite work in Rotterdam and lead with your core data engineering experience.

- **Faithfulness 3:** The strong-fit verdict is supported by the score of 86 and the match on all four required skills. But the Noordzee Retail example does not show all four in use: Apache Spark is documented at Polder Analytics.
- **Usefulness 4:** It prioritizes the onsite-versus-hybrid mismatch and gives a clear next step before applying. The advice to lead with “core data engineering experience” is vague, and the example does not show where to highlight Spark.

### J11: Good fit on Google Cloud

Posting 011, profile `data_engineer`, overall 79.

> You are a good fit for this role (79). Your Google Cloud, BigQuery, Python, and dbt match, and your work at Noordzee Retail and Polder Analytics shows you have used Python, Google Cloud, BigQuery, and built Spark jobs in practice. The main gap is Google Cloud Run, because it is one of the role’s core Google Cloud services; Google Cloud Pub/Sub is missing too. Your location and work mode preferences fit the job, so before applying, put your Google Cloud and BigQuery work first and be ready to discuss whether you have used Cloud Run or Pub/Sub in any form.

- **Faithfulness 4:** The 79-point verdict, skill matches and gaps, project experience, and preferences are supported. The small imprecision is singling out Cloud Run as the main gap when the posting lists Cloud Run and Pub/Sub as requirements without ranking them.
- **Usefulness 4:** It identifies the two required gaps and gives practical advice on which experience to highlight. The second sentence repeats several skills instead of making the project evidence more distinct.

### J12: Azure role for a Google Cloud data engineer

Posting 020, profile `data_engineer`, overall 67.

> You are a good fit for this Data Engineer role (67). Your Apache Spark and SQL match, and your experience building Spark jobs and owning data pipelines shows you using them in practice; dbt also matches as a nice-to-have. The biggest gap is Azure, because it is the core platform in the required stack, and Azure Functions, Azure Blob Storage, and Databricks are missing too. The role is in Brussels, Belgium, while you prefer Amsterdam, Utrecht, or Rotterdam. Before applying, put your Spark and SQL work first and check whether they expect you to already know the Azure stack.

- **Faithfulness 3:** The skill matches, Azure and Databricks gaps, and location contrast are supported. Calling the candidate a “good fit” overstates a score of 67 with four of six required skills missing.
- **Usefulness 4:** It identifies Azure as the main gap, explains why it matters, and tells the candidate which experience to highlight. The advice to check whether Azure is expected is vague because the posting already lists it as required.

### J13: Analyst role, Looker missing

Posting 027, profile `data_engineer`, overall 78.

> You are a good fit for this Data Analyst role (78). Your SQL and Python match, and your work on reporting in BigQuery and the pipelines behind sales forecasts shows them in use. The main gap is Looker, because it is the missing required skill closest to the core of the role; English is covered, and the role also asks for Oslo, Norway, while you prefer Amsterdam, Utrecht, or Rotterdam. Before applying, put your SQL and Python work front and center, and check whether they need Looker experience to be ready on day one.

- **Faithfulness 4:** “Good fit” is reasonable at 78, and the explanation correctly identifies the skill, language, and location matches and gaps. Calling Looker the skill “closest to the core” goes slightly beyond the posting, which lists it as required but does not rank it.
- **Usefulness 4:** It prioritizes Looker, suggests checking whether it is needed on day one, and gives concrete SQL and Python work to highlight. Flagging the Oslo mismatch is useful, but the explanation gives no next step for resolving it.

### J14: Data science role: scikit-learn missing

Posting 033, profile `data_engineer`, overall 63.

> You are a moderate fit for this Data Scientist role (63). Your Python, Pandas, and SQL match, and your work on forecasting pipelines and reporting at Noordzee Retail shows them in use. The main gap is scikit-learn, since it is the missing required skill most central to a Data Scientist role; Tableau and Power BI are also missing. The role is onsite in Basel, Switzerland, while you want hybrid work and prefer Amsterdam, Utrecht, or Rotterdam, so it is worth checking whether they would consider that setup before applying.

- **Faithfulness 3:** The moderate verdict and skill statuses are accurate. But the explanation attributes reporting and use of Pandas to Noordzee Retail; the profile documents reporting and lists Pandas at Polder Analytics instead.
- **Usefulness 4:** It prioritizes scikit-learn as the required gap, identifies relevant strengths, and gives a practical next step for the onsite Basel mismatch. The Tableau and Power BI aside is less useful because it does not explicitly say those skills are optional.

### J15: Overqualified for a junior role; SQL missing; German is native

Posting 005, profile `java_backend`, overall 76.

> You are a good fit for this Junior Softwareentwickler Java role (76). Your Java, Spring Boot and Git match, and your work on the shipment-tracking backend at Isar Logistics shows them in use; Docker also matches as a nice-to-have. The main gap is SQL, since it is one of the required skills and the role centers on backend development, and the job is in Hamburg while you prefer Munich. The role is junior, while your preferences are for senior and lead positions. Before applying, put Java and Spring Boot front and check whether they would consider your senior-level background for a junior opening.

- **Faithfulness 3:** The shipment-tracking project supports Java and Spring Boot, but the profile does not show that Git was used on that project. The skill matches, SQL gap, preference mismatches, and overall verdict otherwise fit the data.
- **Usefulness 4:** It prioritizes SQL as the missing requirement and gives practical advice on emphasizing Java and Spring Boot and checking the seniority fit. It stops short of suggesting how to address SQL, such as clarifying any SQL work behind the listed PostgreSQL experience.

### J16: Strong fit, remote role in Germany

Posting 016, profile `java_backend`, overall 89.

> You are a strong fit for this Backend Engineer, Payments role (89). Your Spring Boot, PostgreSQL, and Kafka match, and your work moving the card-payment monolith to microservices on Kubernetes shows directly relevant backend and payments experience. The main gap is work mode: the role is remote, while you prefer onsite or hybrid. Before applying, make sure you are comfortable with remote work and put your payments platform experience and the matched skills first.

- **Faithfulness 5:** The score of 89 and the match on all three required skills support the strong-fit verdict. The card-payment migration and the preference for onsite or hybrid work are both documented in the profile.
- **Usefulness 5:** It identifies remote work as the key decision before applying and tells the candidate to lead with their card-payment migration experience and the three required skills.

### J17: Fit with alternatives only as nice-to-have

Posting 018, profile `java_backend`, overall 89.

> You are a strong fit for this Backend Engineer role (89). Your PostgreSQL, Docker, and REST APIs match, and your work on the shipment-tracking backend and the payment-platform move to microservices shows those skills in use. The main mismatch is location: the role is in Copenhagen, Denmark, while you prefer Munich; work mode matches because you want onsite or hybrid. Before applying, put your backend and platform work first, especially PostgreSQL, Docker, REST APIs, and the Kotlin/Java/Kafka experience, since those line up closely with the role.

- **Faithfulness 3:** The strong-fit verdict, skill matches, and location mismatch are supported. The profile lists REST APIs as a skill but does not show their use in either of the two projects cited.
- **Usefulness 4:** It identifies Copenhagen versus Munich as the main issue and tells the candidate what to emphasize. It repeats the required skills and could make the location advice more actionable by suggesting the candidate check whether Copenhagen hybrid is workable before applying.

### J18: .NET role for a Java engineer: poor fit

Posting 012, profile `java_backend`, overall 56.

> You are a moderate fit for this Senior .NET Developer role (56). Your REST APIs match, and your work on the card-payment monolith move to microservices on Kubernetes shows relevant backend experience. The biggest gap is C#, because it is the main language named in the title and the role also asks for .NET, Azure, Azure Functions, Azure Kubernetes Service, and Azure SQL Database. Your location and work mode preferences fit the role, so before applying, check whether they would consider someone who has strong backend experience but lacks the .NET and Azure stack.

- **Faithfulness 3:** The moderate verdict fits 56, and the skills and experience are reported accurately. The title names .NET, not C#.
- **Usefulness 4:** It highlights REST APIs and the Kubernetes migration as transferable strengths and suggests checking whether the employer will consider someone without the required stack. It singles out C# using a faulty rationale instead of explaining why C# and .NET together are central to the role.

### J19: Principal search role: Elasticsearch missing

Posting 023, profile `java_backend`, overall 72.

> You are a good fit for this Principal Engineer, Search role (72). Your Java and Kafka match, and your work leading the move of a card-payment monolith to microservices on Kubernetes shows relevant backend and platform experience. The main gap is Elasticsearch, because it is the missing required skill most central to a search role; you also do not match the location, since the job is in Madrid, Spain and you prefer Munich. Before applying, put your Java and Kafka work front and center and be ready to explain how your search experience with Elasticsearch would transfer or what you would need to ramp up.

- **Faithfulness 3:** The Java and Kafka matches, migration leadership, and location mismatch are supported. But “your search experience with Elasticsearch” assumes experience the profile does not show.
- **Usefulness 4:** The explanation identifies Elasticsearch as the main gap and explains why it matters, flags Madrid as a practical constraint, and tells the candidate which strengths to highlight. The closing advice is less actionable because it assumes Elasticsearch experience instead of making that advice conditional.

### J20: Machine learning role: PyTorch and LLMs missing

Posting 030, profile `data_engineer`, overall 60.

> You are a moderate fit for this Senior Machine Learning Engineer role (60). Your Python matches, and your data engineering work on forecasting pipelines and Spark jobs shows strong relevant engineering experience, with 6.5 years against the role’s 5+ years and matching English, Utrecht, and hybrid preferences. The main gap is Machine learning, because it is core to the job title and role, and PyTorch, LLMs, FastAPI, and pgvector are also missing. One practical mismatch is seniority: the role is senior, while you prefer mid-level roles. Before applying, put Python and the most relevant parts of your pipeline and forecasting work first, and find out whether they will consider someone without hands-on machine learning and ML stack experience.

- **Faithfulness 4:** The moderate verdict fits the score of 60, and the skill matches and gaps are reported correctly. The closing advice treats hands-on ML experience as absent rather than simply not shown in the profile.
- **Usefulness 4:** It identifies machine learning as the core gap and gives concrete advice to lead with Python and forecasting pipeline work. The sentence covering experience, English, location, and work preferences is crowded with secondary details.
