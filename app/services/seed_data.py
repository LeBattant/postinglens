"""Skill aliases: canonical name -> other spellings seen in postings.

Rules for adding entries (the eval's skill F1 depends on them, so keep them consistent):
- The canonical name is the usual official spelling ("PostgreSQL", "Node.js", "CI/CD").
- Cloud services are their own skill ("AWS Lambda", "Amazon SQS"), separate from the platform
  ("AWS"). A posting that lists both mentions both.
- Leave out ambiguous aliases: "tf" (Terraform or TensorFlow), "es" (Elasticsearch or ES modules),
  "go" is kept because postings use it for the language far more than for anything else.
- Aliases are matched case- and whitespace-insensitively (app/services/skills.normalize_key), so
  "Postgres" and "postgres " need only one entry. A canonical name always matches itself.
"""

SKILL_ALIASES: dict[str, list[str]] = {
    # Languages
    "Python": ["python3", "py"],
    "JavaScript": ["js", "ecmascript"],
    "TypeScript": ["ts"],
    "Go": ["golang"],
    "Java": [],
    "Kotlin": [],
    "C#": ["csharp", "c sharp"],
    "C++": ["cpp"],
    "Rust": [],
    "Ruby": [],
    "PHP": [],
    "Swift": [],
    "Scala": [],
    "SQL": [],
    "Bash": ["shell scripting", "bash scripting"],
    # Web and backend frameworks
    "FastAPI": ["fast api"],
    "Django": [],
    "Flask": [],
    "Node.js": ["node", "nodejs"],
    "Express": ["express.js", "expressjs"],
    "Spring Boot": ["springboot", "spring"],
    "Ruby on Rails": ["rails", "ror"],
    "Laravel": [],
    ".NET": ["dotnet", ".net core", "asp.net", "asp.net core"],
    "React": ["reactjs", "react.js"],
    "Vue.js": ["vue", "vuejs"],
    "Angular": ["angularjs"],
    "Next.js": ["nextjs", "next"],
    "HTML": ["html5"],
    "CSS": ["css3"],
    "Tailwind CSS": ["tailwind", "tailwindcss"],
    "GraphQL": [],
    "REST APIs": ["rest", "rest api", "restful", "restful apis", "rest apis"],
    "gRPC": [],
    # Data stores and messaging
    "PostgreSQL": ["postgres", "psql", "pg", "postgre"],
    "MySQL": [],
    "SQLite": [],
    "MongoDB": ["mongo"],
    "Redis": [],
    "Elasticsearch": ["elastic search"],
    "Kafka": ["apache kafka"],
    "RabbitMQ": ["rabbit mq"],
    "Snowflake": [],
    "pgvector": [],
    # Cloud and infrastructure
    "AWS": ["amazon web services"],
    "AWS Lambda": ["lambda", "lambda functions"],
    "Amazon S3": ["s3", "aws s3"],
    "Amazon SQS": ["sqs", "aws sqs"],
    "Amazon RDS": ["rds", "aws rds"],
    "Amazon ECS": ["ecs", "aws ecs"],
    "Google Cloud": ["gcp", "google cloud platform"],
    "Azure": ["microsoft azure"],
    "Docker": ["containers", "containerization"],
    "Kubernetes": ["k8s", "kube"],
    "Terraform": [],
    "AWS CDK": ["cdk"],
    "Ansible": [],
    "Linux": [],
    "Git": [],
    "CI/CD": [
        "ci cd",
        "cicd",
        "continuous integration",
        "continuous delivery",
        "ci/cd pipeline",
        "ci/cd pipelines",
    ],
    "GitHub Actions": ["gh actions"],
    "GitLab CI": ["gitlab-ci", "gitlab ci/cd"],
    "Jenkins": [],
    # Data and machine learning
    "Pandas": [],
    "NumPy": [],
    "Apache Spark": ["spark", "pyspark"],
    "Airflow": ["apache airflow"],
    "dbt": ["data build tool"],
    "Power BI": ["powerbi", "power-bi"],
    "Tableau": [],
    "Excel": ["ms excel", "microsoft excel"],
    "Machine learning": ["ml"],
    "PyTorch": ["torch"],
    "TensorFlow": [],
    "scikit-learn": ["sklearn", "scikit learn"],
    "LLMs": ["llm", "large language models"],
    # Practices
    "Event-driven architecture": ["event-driven architectures", "event driven architecture", "eda"],
    "Microservices": [
        "microservice",
        "microservice architecture",
        "microservice architectures",
        "microservices architecture",
    ],
    "Test-driven development": ["tdd"],
    "Agile": ["scrum"],
}

# Skill -> skills it implies, for matching (finding F10): a candidate with Amazon S3 has AWS. One
# direction only: knowing AWS does not mean knowing S3. Applied transitively (Next.js -> React ->
# JavaScript). Only safe implications: a service implies its platform, a framework its language,
# a CI tool CI/CD. All names must be canonical names from SKILL_ALIASES (a test checks).
SKILL_IMPLIES: dict[str, list[str]] = {
    # Cloud services imply their platform
    "AWS Lambda": ["AWS"],
    "Amazon S3": ["AWS"],
    "Amazon SQS": ["AWS"],
    "Amazon RDS": ["AWS"],
    "Amazon ECS": ["AWS"],
    "AWS CDK": ["AWS"],
    # Frameworks and libraries imply their language
    "FastAPI": ["Python"],
    "Django": ["Python"],
    "Flask": ["Python"],
    "Pandas": ["Python"],
    "NumPy": ["Python"],
    "PyTorch": ["Python"],
    "scikit-learn": ["Python"],
    "Spring Boot": ["Java"],
    "Ruby on Rails": ["Ruby"],
    "Laravel": ["PHP"],
    "Express": ["Node.js"],
    "Node.js": ["JavaScript"],
    "React": ["JavaScript"],
    "Vue.js": ["JavaScript"],
    "Angular": ["TypeScript"],
    "Next.js": ["React"],
    "TypeScript": ["JavaScript"],
    "pgvector": ["PostgreSQL"],
    # CI tools imply the practice
    "GitHub Actions": ["CI/CD"],
    "GitLab CI": ["CI/CD"],
    "Jenkins": ["CI/CD"],
}
