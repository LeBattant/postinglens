# PostingLens on AWS

Every step that creates the AWS resources (steps 3.3 to 3.7 of the
[roadmap](../docs/roadmap.md)), and the teardown that removes them all. The layout and its reasons are in
[ADR-022](../docs/decisions.md#adr-022-lambda-behind-a-function-url-not-api-gateway) (Lambda
behind a Function URL) and
[ADR-023](../docs/decisions.md#adr-023-public-rds-closed-by-tls-and-credentials-lambda-outside-a-vpc)
(public RDS, closed by TLS and credentials); the deploys in
[ADR-024](../docs/decisions.md#adr-024-deploys-from-github-actions-through-oidc-versions-behind-an-alias).

```
browser ── HTTPS ──> CloudFront ── OAC ──> private S3 bucket (the built frontend)
   │
   └──── HTTPS ──> Function URL of alias "live" ──> Lambda "postinglens" (container image from ECR)
                                               ├── TLS, verify-full ──> RDS Postgres 17 + pgvector
                                               ├── HTTPS ──> S3 bucket (uploaded postings)
                                               ├── HTTPS ──> Secrets Manager (DATABASE_URL, OPENAI_API_KEY)
                                               └── HTTPS ──> OpenAI

GitHub Actions (main) ── OIDC ──> role "postinglens-deploy" ──> push image, publish version,
                                                                migrate, move "live"
```

The commands are for **PowerShell** with the AWS CLI v2, run from the repository root, one at a
time, checking each result before the next. They are deliberately plain CLI calls, not
infrastructure as code (that is stretch goal S.3). Everything is tagged `project=postinglens`,
which the last step of the teardown uses to check that nothing is left.

**This creates resources that cost money** (about $18 a month while the database runs; see
[Costs](#costs)). The AWS Budget from step 0.1 should exist before you start.

## 0. Session variables

Run this block at the start of every PowerShell session that uses the commands below. It only
reads; later steps fill in the rest, and the lookups at the end work again in a new session once
the resources exist.

```powershell
$env:AWS_PROFILE = "<your IAM Identity Center profile>"
aws sso login
$Region = "us-west-2"
$env:AWS_DEFAULT_REGION = $Region
$Account = aws sts get-caller-identity --query Account --output text
$Registry = "$Account.dkr.ecr.$Region.amazonaws.com"
$Repo = "$Registry/postinglens"
$Bucket = "postinglens-uploads-$Account"
$EcrConfig = "$HOME\.docker-ecr"
```

Once the resources exist, these get the rest back in a new session:

```powershell
$DbHost = aws rds describe-db-instances --db-instance-identifier postinglens --query "DBInstances[0].Endpoint.Address" --output text
$SecretArn = aws secretsmanager describe-secret --secret-id postinglens/app --query ARN --output text
$RoleArn = aws iam get-role --role-name postinglens-lambda --query Role.Arn --output text
$ApiUrl = aws lambda get-function-url-config --function-name postinglens --qualifier live --query FunctionUrl --output text
$WebBucket = "postinglens-web-$Account"
$DistributionId = aws cloudfront list-distributions --query "DistributionList.Items[?Origins.Items[0].DomainName=='$WebBucket.s3.$Region.amazonaws.com'].Id | [0]" --output text
$WebDomain = aws cloudfront get-distribution --id $DistributionId --query Distribution.DomainName --output text
```

`us-west-2` is a suggestion: any region with RDS PostgreSQL 17 and `db.t4g.micro` works. Pick
once; every resource below lives in it.

## 1. Container registry and the first image

The image is built from the current commit, so build from a clean, merged `main`.

```powershell
aws ecr create-repository --repository-name postinglens --image-tag-mutability IMMUTABLE --image-scanning-configuration scanOnPush=true --tags Key=project,Value=postinglens
aws ecr put-lifecycle-policy --repository-name postinglens --lifecycle-policy-text file://infra/ecr-lifecycle.json
New-Item -ItemType Directory -Force $EcrConfig | Out-Null
@{ auths = @{ $Registry = @{} } } | ConvertTo-Json | Set-Content -Encoding ascii "$EcrConfig\config.json"
cmd /c "aws ecr get-login-password | docker --config $EcrConfig login --username AWS --password-stdin $Registry"
$Tag = git rev-parse --short=12 HEAD
docker build --target lambda --platform linux/amd64 --provenance=false --sbom=false -t "${Repo}:$Tag" .
docker --config $EcrConfig push "${Repo}:$Tag"
```

- The ECR login has its own Docker config folder, `$EcrConfig`, for two Windows problems:
  - Windows PowerShell 5.1 changes text piped into a program, and ECR answers the login with
    `400 Bad Request`. Piping through `cmd /c` passes the token unchanged.
  - The ECR token (about 3,000 characters) is too long for the Windows Credential Manager that
    Docker Desktop stores logins in (`error storing credentials … The stub received bad data`).
    A config that already lists the registry under `auths` makes Docker keep the token in that
    file instead. It is stored unencrypted and expires after 12 hours; run the `cmd /c` login
    line again after that.
- Tags are immutable: a tag is a commit, and pushing the same commit twice fails instead of
  silently replacing the image Lambda runs.
- `--provenance=false --sbom=false`: Lambda refuses images whose manifest carries build
  attestations, which Docker Desktop adds by default.
- The lifecycle policy keeps the 10 newest images.

## 2. Database (RDS PostgreSQL 17)

A parameter group that requires TLS and logs connections, a security group that opens 5432 (the
reason it is open to everyone is in ADR-023), and the instance. The master password is
generated and stored by RDS in its own Secrets Manager secret; nobody types it.

```powershell
$PgVersion = aws rds describe-db-engine-versions --engine postgres --query "DBEngineVersions[?starts_with(EngineVersion,'17.')]|[-1].EngineVersion" --output text
$PgVersion
aws rds create-db-parameter-group --db-parameter-group-name postinglens-pg17 --db-parameter-group-family postgres17 --description "PostingLens: TLS required, connections logged" --tags Key=project,Value=postinglens
aws rds modify-db-parameter-group --db-parameter-group-name postinglens-pg17 --parameters "ParameterName=rds.force_ssl,ParameterValue=1,ApplyMethod=pending-reboot" "ParameterName=log_connections,ParameterValue=1,ApplyMethod=pending-reboot"
$VpcId = aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text
$DbSg = aws ec2 create-security-group --group-name postinglens-db --description "PostingLens RDS: 5432 from anywhere, TLS and credentials are the control (ADR-023)" --vpc-id $VpcId --tag-specifications "ResourceType=security-group,Tags=[{Key=project,Value=postinglens}]" --query GroupId --output text
aws ec2 authorize-security-group-ingress --group-id $DbSg --protocol tcp --port 5432 --cidr 0.0.0.0/0
aws logs create-log-group --log-group-name /aws/rds/instance/postinglens/postgresql --tags project=postinglens
aws logs put-retention-policy --log-group-name /aws/rds/instance/postinglens/postgresql --retention-in-days 14
aws rds create-db-instance --db-instance-identifier postinglens --engine postgres --engine-version $PgVersion --db-instance-class db.t4g.micro --allocated-storage 20 --storage-type gp3 --storage-encrypted --db-name postinglens --master-username pl_admin --manage-master-user-password --publicly-accessible --vpc-security-group-ids $DbSg --db-parameter-group-name postinglens-pg17 --no-multi-az --backup-retention-period 1 --auto-minor-version-upgrade --deletion-protection --enable-cloudwatch-logs-exports postgresql --tags Key=project,Value=postinglens
aws rds wait db-instance-available --db-instance-identifier postinglens
$DbHost = aws rds describe-db-instances --db-instance-identifier postinglens --query "DBInstances[0].Endpoint.Address" --output text
```

- `pending-reboot` works for every parameter; the group is attached when the instance is
  created, so the values apply from its first start.
- `$PgVersion` should print a 17.x version. pgvector 0.8 (what `docker-compose.yml` runs) is
  available on RDS from 17.1.
- If `describe-vpcs` prints `None`, the account has no default VPC: `aws ec2 create-default-vpc`
  creates one, then run that line again.
- Creating the instance takes about 10 minutes; `wait` returns when it is ready.

## 3. App role and the vector extension

Run once, as the master user, with `psql` from the local pgvector image and the same TLS check
the Lambda uses ([infra/rds-bootstrap.sql](rds-bootstrap.sql)). The app role's password is
random, generated by AWS, and never typed or shown.

```powershell
$MasterSecretArn = aws rds describe-db-instances --db-instance-identifier postinglens --query "DBInstances[0].MasterUserSecret.SecretArn" --output text
$Master = aws secretsmanager get-secret-value --secret-id $MasterSecretArn --query SecretString --output text | ConvertFrom-Json
$AppPassword = aws secretsmanager get-random-password --password-length 40 --exclude-punctuation --query RandomPassword --output text
docker run --rm -e "PGPASSWORD=$($Master.password)" -v "${PWD}\infra:/infra:ro" -v "${PWD}\certs:/certs:ro" pgvector/pgvector:0.8.0-pg17 psql "host=$DbHost dbname=postinglens user=pl_admin sslmode=verify-full sslrootcert=/certs/rds-global-bundle.pem" -v ON_ERROR_STOP=1 -v "app_password=$AppPassword" -f /infra/rds-bootstrap.sql
Remove-Variable Master
```

It prints `CREATE EXTENSION`, `CREATE ROLE`, `GRANT`, `GRANT`. Keep this PowerShell session open
until step 5: `$AppPassword` exists only in it and goes into the secret there.

## 4. Schema, skill aliases and an API key

The database is reachable from your machine (ADR-023), so the migrations and the seed run
locally, as the app role, with TLS verified against the same CA bundle. The seed and the API
key are only ever done this way; later migrations come with each deploy (step 10), from the
Lambda's migrate mode.

```powershell
$env:DATABASE_URL = "postgresql+psycopg://postinglens_app:${AppPassword}@${DbHost}:5432/postinglens?sslmode=verify-full&sslrootcert=certs/rds-global-bundle.pem"
uv run alembic upgrade head
uv run python -m scripts.seed
uv run python -m scripts.create_user --name "Demo user"
Remove-Item Env:DATABASE_URL
```

- Save the API key `create_user` prints: it cannot be shown again.
- **Do not skip `Remove-Item`**: while `DATABASE_URL` is set in this session, `make dev`,
  `make migrate`, `make seed` and the demo scripts talk to the AWS database instead of the
  local one.

## 5. Uploads bucket

Private (public access blocked, which is also the default for new buckets), TLS only, and
encrypted at rest with S3's own keys (the default).

```powershell
aws s3api create-bucket --bucket $Bucket --create-bucket-configuration LocationConstraint=$Region
aws s3api put-public-access-block --bucket $Bucket --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket $Bucket --tagging "TagSet=[{Key=project,Value=postinglens}]"
$BucketPolicy = Join-Path $env:TEMP "postinglens-bucket-policy.json"
[IO.File]::WriteAllText($BucketPolicy, (Get-Content infra/policies/uploads-bucket-policy.json -Raw).Replace("{{BUCKET}}", $Bucket))
aws s3api put-bucket-policy --bucket $Bucket --policy "file://$BucketPolicy"
Remove-Item $BucketPolicy
```

In `us-east-1` only, leave out `--create-bucket-configuration ...` (S3 rejects it there).

## 6. The app's secret

One secret, `postinglens/app`, a JSON object with the database URL (the app role, TLS verified
against the bundle inside the image) and the OpenAI key. The Lambda reads it at cold start
(`app/core/aws_secrets.py`); its configuration holds only the secret's name.

Use a separate OpenAI key for AWS, with its own monthly limit in the OpenAI dashboard, so it
can be revoked without touching local development. `Read-Host -AsSecureString` keeps it out of
the screen and the PowerShell history; the temporary file avoids Windows PowerShell's broken
quoting of JSON on the command line, and is deleted right after.

```powershell
$LambdaDbUrl = "postgresql+psycopg://postinglens_app:${AppPassword}@${DbHost}:5432/postinglens?sslmode=verify-full&sslrootcert=/var/task/certs/rds-global-bundle.pem"
$OpenAiSecure = Read-Host "OpenAI API key for AWS" -AsSecureString
$OpenAiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($OpenAiSecure))
$SecretFile = Join-Path $env:TEMP "postinglens-secret.json"
[IO.File]::WriteAllText($SecretFile, (@{ DATABASE_URL = $LambdaDbUrl; OPENAI_API_KEY = $OpenAiKey } | ConvertTo-Json -Compress))
aws secretsmanager create-secret --name postinglens/app --description "PostingLens Lambda settings: DATABASE_URL, OPENAI_API_KEY" --secret-string "file://$SecretFile" --tags Key=project,Value=postinglens
Remove-Item $SecretFile
Remove-Variable OpenAiKey, OpenAiSecure, LambdaDbUrl, AppPassword
$SecretArn = aws secretsmanager describe-secret --secret-id postinglens/app --query ARN --output text
```

To change a value later (a new OpenAI key, a rotated password), `put-secret-value` with a new
file the same way; running functions pick it up at their next cold start.

## 7. Logs and the Lambda role

The role may write to its own log group, read and write uploaded postings in its bucket (only
under `postings/`), and read its one secret
([infra/policies/lambda-permissions.json](policies/lambda-permissions.json)). Nothing else:
no wildcards, no managed policies.

```powershell
aws logs create-log-group --log-group-name /aws/lambda/postinglens --tags project=postinglens
aws logs put-retention-policy --log-group-name /aws/lambda/postinglens --retention-in-days 14
aws iam create-role --role-name postinglens-lambda --assume-role-policy-document file://infra/policies/lambda-trust.json --tags Key=project,Value=postinglens
$RolePolicy = Join-Path $env:TEMP "postinglens-lambda-policy.json"
[IO.File]::WriteAllText($RolePolicy, (Get-Content infra/policies/lambda-permissions.json -Raw).Replace("{{REGION}}", $Region).Replace("{{ACCOUNT}}", $Account).Replace("{{BUCKET}}", $Bucket).Replace("{{SECRET_ARN}}", $SecretArn))
aws iam put-role-policy --role-name postinglens-lambda --policy-name postinglens-lambda --policy-document "file://$RolePolicy"
Remove-Item $RolePolicy
$RoleArn = aws iam get-role --role-name postinglens-lambda --query Role.Arn --output text
```

The log group is created here, not by Lambda, so it has a retention period and the role does not
need `logs:CreateLogGroup`.

## 8. The function, its alias and its URL

120 s timeout and the Function URL from ADR-022. The environment holds no secret, only the
secret's name. Reserved concurrency 10 caps parallel copies (OpenAI spend in a flood, database
connections).

The URL belongs to the alias `live`, not to the function itself (ADR-024): every deploy
publishes a numbered version, migrates with it, and then moves `live` to it, so the code being
deployed never serves a request before its migration has run, and going back is moving the
alias.

```powershell
aws lambda create-function --function-name postinglens --package-type Image --code "ImageUri=${Repo}:$Tag" --role $RoleArn --timeout 120 --memory-size 1024 --environment "Variables={ENVIRONMENT=prod,LOG_LEVEL=INFO,STORAGE_BACKEND=s3,S3_BUCKET=$Bucket,APP_SECRET_ID=postinglens/app}" --tags project=postinglens
aws lambda wait function-active-v2 --function-name postinglens
aws lambda get-account-settings --query AccountLimit.ConcurrentExecutions
aws lambda put-function-concurrency --function-name postinglens --reserved-concurrent-executions 10
$Version = aws lambda publish-version --function-name postinglens --description $Tag --query Version --output text
aws lambda create-alias --function-name postinglens --name live --function-version $Version
aws lambda create-function-url-config --function-name postinglens --qualifier live --auth-type NONE --cors file://infra/function-url-cors.json
aws lambda add-permission --function-name postinglens --qualifier live --statement-id FunctionUrlPublic --action lambda:InvokeFunctionUrl --principal "*" --function-url-auth-type NONE
aws lambda add-permission --function-name postinglens --qualifier live --statement-id FunctionUrlPublicInvoke --action lambda:InvokeFunction --principal "*" --invoked-via-function-url
$ApiUrl = aws lambda get-function-url-config --function-name postinglens --qualifier live --query FunctionUrl --output text
$ApiUrl
```

- If `create-function` says the role cannot be assumed, IAM has not caught up yet: wait ten
  seconds and run it again.
- If `get-account-settings` prints `10`, the account still has the new-account quota: skip
  `put-function-concurrency` (it would fail; the quota is already the cap, ADR-022) and ask for
  an increase in Service Quotas if you want the reserve.
- `--auth-type NONE` makes the URL public; the API's own keys and rate limits (ADR-006,
  ADR-015) decide who gets in. The two permissions say the same: anyone may call the alias,
  but only through its URL (`--invoked-via-function-url`), not through the Lambda API. They are
  on the alias only, so nobody outside AWS can reach a version before `live` points at it.
- CORS allows only the Vite dev server here; step 12 adds the CloudFront domain.

## 9. Check that it works

The first request after a while waits for a cold start (a few seconds).

```powershell
Invoke-RestMethod "${ApiUrl}health"
Invoke-RestMethod "${ApiUrl}ready"
Invoke-RestMethod "${ApiUrl}postings" -Headers @{ "X-API-Key" = "<the key from step 4>" }
```

Expected: `status ok`; `status ok` with `database ok`; an empty list. A `/ready` that says
`unavailable` means the database is unreachable or the TLS check failed: the function's log has
the reason (`aws logs tail /aws/lambda/postinglens --since 10m`).

These cost nothing beyond AWS. An extraction (`POST /postings`, then
`POST /postings/{id}/extractions`) calls OpenAI: well under a cent, on the AWS key.

## 10. Deploy pipeline (GitHub Actions through OIDC)

`.github/workflows/deploy.yml` deploys every commit on `main` once CI has passed on it
(ADR-024). It gets into AWS with a role that trusts GitHub's OIDC token, and only for this
repository's `main` branch ([infra/policies/deploy-trust.json](policies/deploy-trust.json)):
there are no AWS keys stored in GitHub. The role may push to the `postinglens` repository,
publish and invoke versions of the `postinglens` function, move its aliases, and see and start
the `postinglens` database
([infra/policies/deploy-permissions.json](policies/deploy-permissions.json)). It cannot change
the function's role, environment or URL, read the secret, or touch anything else. Lambda does
read the secret when the deploy invokes the new version to migrate, with the function's own role.

```powershell
aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com --client-id-list sts.amazonaws.com --tags Key=project,Value=postinglens
$DeployTrust = Join-Path $env:TEMP "postinglens-deploy-trust.json"
[IO.File]::WriteAllText($DeployTrust, (Get-Content infra/policies/deploy-trust.json -Raw).Replace("{{ACCOUNT}}", $Account))
aws iam create-role --role-name postinglens-deploy --assume-role-policy-document "file://$DeployTrust" --max-session-duration 3600 --tags Key=project,Value=postinglens
Remove-Item $DeployTrust
$DeployPolicy = Join-Path $env:TEMP "postinglens-deploy-policy.json"
[IO.File]::WriteAllText($DeployPolicy, (Get-Content infra/policies/deploy-permissions.json -Raw).Replace("{{REGION}}", $Region).Replace("{{ACCOUNT}}", $Account))
aws iam put-role-policy --role-name postinglens-deploy --policy-name postinglens-deploy --policy-document "file://$DeployPolicy"
Remove-Item $DeployPolicy
$DeployRoleArn = aws iam get-role --role-name postinglens-deploy --query Role.Arn --output text
gh variable set AWS_REGION --body $Region
gh secret set AWS_DEPLOY_ROLE_ARN --body $DeployRoleArn
```

- The trust policy names the repository the way its tokens do. This one uses GitHub's
  immutable subject, `repo:<owner>@<owner id>/<repo>@<repo id>:ref:refs/heads/main`;
  `gh api repos/<owner>/<repo>/actions/oidc/customization/sub` prints the prefix a repository
  uses (`sub_claim_prefix`). A fork or a copy of this repository must put its own there.
- An account has one OIDC provider per URL. If `create-open-id-connect-provider` says it
  already exists, another project made it: use it as it is (the teardown then leaves it).
- If the AWS CLI asks for `--thumbprint-list`, it is older than IAM's current behaviour (AWS
  checks GitHub's certificate itself); update the CLI.
- The region is a repository *variable*. The role's ARN (like the bucket and the distribution in
  step 12) is a *secret*: not a credential, but a public repository's workflow logs are public,
  and GitHub masks secrets in them. Without `gh`: Settings → Secrets and variables → Actions.
- The deploy needs the database running: the new version migrates before it serves. A stopped
  database (step 13) is started by the deploy, which waits for it (5 to 10 minutes).
- After a change to `deploy-permissions.json`, apply it again with the four `$DeployPolicy`
  lines above.

### If the URL was made before the alias (3.3 as first written)

A function URL created on the function itself always serves `$LATEST`, which `update-function-code`
replaces before the migration runs. Move it to an alias once; the URL changes.

```powershell
$Version = aws lambda publish-version --function-name postinglens --description "before the pipeline" --query Version --output text
aws lambda create-alias --function-name postinglens --name live --function-version $Version
aws lambda delete-function-url-config --function-name postinglens
aws lambda remove-permission --function-name postinglens --statement-id FunctionUrlPublic
aws lambda remove-permission --function-name postinglens --statement-id FunctionUrlPublicInvoke
```

Then the last five commands of [step 8](#8-the-function-its-alias-and-its-url), from
`create-function-url-config` on.

## 11. Metrics, dashboard and the 5xx alarm

What the dashboard shows comes from two places
([ADR-025](../docs/decisions.md#adr-025-metrics-from-the-function-url-and-from-log-metric-filters)):

- **Requests, 4xx, 5xx and request latency** are the Function URL's own metrics
  (`AWS/Lambda`: `UrlRequestCount`, `Url4xxCount`, `Url5xxCount`, `UrlRequestLatency`), free and
  already there.
- **LLM latency, tokens and failed calls** come from the `llm call` line the app already logs
  for every OpenAI attempt (ADR-005). Four metric filters on the function's log group turn its
  fields into metrics in the `PostingLens` namespace; the app does not change. Each filter is
  a whole request in [infra/cloudwatch/](cloudwatch/), passed with `--cli-input-json`: Windows
  PowerShell would strip the quotes inside a pattern given on the command line.

The alarm emails when any request gets a 5xx within 5 minutes, and again when it clears.

```powershell
aws logs put-metric-filter --cli-input-json file://infra/cloudwatch/filter-llm-latency.json
aws logs put-metric-filter --cli-input-json file://infra/cloudwatch/filter-llm-input-tokens.json
aws logs put-metric-filter --cli-input-json file://infra/cloudwatch/filter-llm-output-tokens.json
aws logs put-metric-filter --cli-input-json file://infra/cloudwatch/filter-llm-failed-calls.json
$Dashboard = Join-Path $env:TEMP "postinglens-dashboard.json"
[IO.File]::WriteAllText($Dashboard, (Get-Content infra/cloudwatch/dashboard.json -Raw).Replace("{{REGION}}", $Region))
aws cloudwatch put-dashboard --dashboard-name postinglens --dashboard-body "file://$Dashboard"
Remove-Item $Dashboard
$TopicArn = aws sns create-topic --name postinglens-alarms --tags Key=project,Value=postinglens --query TopicArn --output text
$AlarmEmail = Read-Host "Email address for alarms"
aws sns subscribe --topic-arn $TopicArn --protocol email --notification-endpoint $AlarmEmail
aws cloudwatch put-metric-alarm --alarm-name postinglens-5xx --alarm-description "PostingLens API answered 5xx (infra/README.md step 11)" --namespace AWS/Lambda --metric-name Url5xxCount --dimensions Name=FunctionName,Value=postinglens --statistic Sum --period 300 --evaluation-periods 1 --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching --alarm-actions $TopicArn --ok-actions $TopicArn --tags Key=project,Value=postinglens
```

- `put-dashboard` prints `"DashboardValidationMessages": []` when the body is valid.
- **Confirm the subscription:** AWS sends an email with a link; until it is clicked, alarms
  send nothing. `aws sns list-subscriptions-by-topic --topic-arn $TopicArn` shows
  `PendingConfirmation` until then.
- **Test the email** without breaking anything: this sets the alarm by hand, and it returns to
  OK at its next evaluation (within 5 minutes), which sends the second email.
  `aws cloudwatch set-alarm-state --alarm-name postinglens-5xx --state-value ALARM --state-reason "Testing the email"`
- `notBreaching`: `Url5xxCount` has no data at all while nothing fails, which must count as OK.
- The metric filters count only lines written after they exist, and the LLM graphs stay empty
  until the first extraction on AWS. A request to `/ready` while the database is stopped answers
  503, which also sets the alarm off: the email then means "the database is stopped".
- The dashboard is at CloudWatch → Dashboards → `postinglens`; it opens on the last 24 hours.

## 12. Frontend hosting (S3 + CloudFront)

The built app is static files in a private bucket that only CloudFront can read (Origin Access
Control); the browser loads it from CloudFront and calls the API at the Function URL directly
([ADR-027](../docs/decisions.md#adr-027-frontend-on-cloudfront-with-a-private-bucket-a-strict-csp-and-app-routes-in-a-cloudfront-function)).
Paths like `/postings/123` are pages of the app, not files, so a CloudFront Function
([infra/web/spa-rewrite.js](web/spa-rewrite.js)) serves `index.html` for any path without a file
extension. A response headers policy adds a Content-Security-Policy that lets the page run only
its own scripts and talk only to the API, plus HSTS, no framing and no referrer.

```powershell
$WebBucket = "postinglens-web-$Account"
$ApiUrl = aws lambda get-function-url-config --function-name postinglens --qualifier live --query FunctionUrl --output text
$ApiOrigin = $ApiUrl.TrimEnd("/")
aws s3api create-bucket --bucket $WebBucket --create-bucket-configuration LocationConstraint=$Region
aws s3api put-public-access-block --bucket $WebBucket --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket $WebBucket --tagging "TagSet=[{Key=project,Value=postinglens}]"
$OacId = aws cloudfront create-origin-access-control --origin-access-control-config "Name=postinglens-web,Description=PostingLens frontend bucket,SigningProtocol=sigv4,SigningBehavior=always,OriginAccessControlOriginType=s3" --query OriginAccessControl.Id --output text
$FnEtag = aws cloudfront create-function --name postinglens-spa --function-config "Comment=index.html for app routes,Runtime=cloudfront-js-2.0" --function-code fileb://infra/web/spa-rewrite.js --query ETag --output text
aws cloudfront publish-function --name postinglens-spa --if-match $FnEtag --query FunctionSummary.Status --output text
$FnArn = aws cloudfront describe-function --name postinglens-spa --stage LIVE --query FunctionSummary.FunctionMetadata.FunctionARN --output text
$HeadersFile = Join-Path $env:TEMP "postinglens-headers.json"
[IO.File]::WriteAllText($HeadersFile, (Get-Content infra/web/headers-policy.json -Raw).Replace("{{API_ORIGIN}}", $ApiOrigin))
$HeadersId = aws cloudfront create-response-headers-policy --response-headers-policy-config "file://$HeadersFile" --query ResponseHeadersPolicy.Id --output text
Remove-Item $HeadersFile
$DistFile = Join-Path $env:TEMP "postinglens-distribution.json"
[IO.File]::WriteAllText($DistFile, (Get-Content infra/web/distribution.json -Raw).Replace("{{BUCKET}}", $WebBucket).Replace("{{REGION}}", $Region).Replace("{{OAC_ID}}", $OacId).Replace("{{HEADERS_POLICY_ID}}", $HeadersId).Replace("{{FUNCTION_ARN}}", $FnArn))
$DistributionId = aws cloudfront create-distribution-with-tags --distribution-config-with-tags "file://$DistFile" --query Distribution.Id --output text
Remove-Item $DistFile
$WebDomain = aws cloudfront get-distribution --id $DistributionId --query Distribution.DomainName --output text
$WebPolicy = Join-Path $env:TEMP "postinglens-web-bucket-policy.json"
[IO.File]::WriteAllText($WebPolicy, (Get-Content infra/policies/web-bucket-policy.json -Raw).Replace("{{BUCKET}}", $WebBucket).Replace("{{ACCOUNT}}", $Account).Replace("{{DISTRIBUTION_ID}}", $DistributionId))
aws s3api put-bucket-policy --bucket $WebBucket --policy "file://$WebPolicy"
Remove-Item $WebPolicy
```

Then the API's CORS gets the new origin, and the deploy role the right to publish the app:

```powershell
$Cors = (Get-Content infra/function-url-cors.json -Raw) | ConvertFrom-Json
$Cors.AllowOrigins = @($Cors.AllowOrigins) + "https://$WebDomain"
$CorsFile = Join-Path $env:TEMP "postinglens-cors.json"
[IO.File]::WriteAllText($CorsFile, ($Cors | ConvertTo-Json -Compress))
aws lambda update-function-url-config --function-name postinglens --qualifier live --cors "file://$CorsFile" --query Cors.AllowOrigins
Remove-Item $CorsFile
$DeployWeb = Join-Path $env:TEMP "postinglens-deploy-web.json"
[IO.File]::WriteAllText($DeployWeb, (Get-Content infra/policies/deploy-web-permissions.json -Raw).Replace("{{BUCKET}}", $WebBucket).Replace("{{ACCOUNT}}", $Account).Replace("{{DISTRIBUTION_ID}}", $DistributionId))
aws iam put-role-policy --role-name postinglens-deploy --policy-name postinglens-deploy-web --policy-document "file://$DeployWeb"
Remove-Item $DeployWeb
gh secret set WEB_BUCKET --body $WebBucket
gh secret set WEB_DISTRIBUTION_ID --body $DistributionId
aws cloudfront wait distribution-deployed --id $DistributionId
"https://$WebDomain"
```

- `publish-function` prints `UNASSOCIATED`: published, not yet used by a distribution.
- The distribution takes a few minutes to reach every edge location; `wait` returns when it has.
- `update-function-url-config` prints both origins: `http://localhost:5173` and the
  CloudFront domain. The domain is not in `infra/function-url-cors.json` because it belongs to
  this account's distribution; a new account gets its own.
- **The app itself is published by the pipeline** (the `web` job of `.github/workflows/deploy.yml`):
  its first run finds no `index.html` in the bucket and deploys. Until then the site answers
  404 (CloudFront may list the bucket, so a missing file is a 404, not a 403). Run the Deploy
  workflow by hand to publish without a merge.
- **Check it:** open the printed URL, sign in with the API key from step 4 (the database must be
  running), and paste a posting. `curl.exe -sI "https://$WebDomain/postings"` shows
  `content-security-policy`, `strict-transport-security` and `x-frame-options: DENY`, and a
  200 for a page that is not a file.

## 13. Stopping the database when idle

The database is most of the cost (see [Costs](#costs)). A small function of its own,
`postinglens-db-idle-stop` ([infra/idle_stop/handler.py](idle_stop/handler.py), ADR-030), runs
every 15 minutes and stops the database once it has been running for at least `IDLE_HOURS` (2)
with no connection at any moment of that time, going by RDS's `DatabaseConnections` metric. A
database just started, by hand or by a deploy, is left alone for those two hours. The role may
see and stop this one database, read metrics, and write its own logs
([infra/policies/idle-stop-permissions.json](policies/idle-stop-permissions.json)).

```powershell
aws logs create-log-group --log-group-name /aws/lambda/postinglens-db-idle-stop --tags project=postinglens
aws logs put-retention-policy --log-group-name /aws/lambda/postinglens-db-idle-stop --retention-in-days 14
aws iam create-role --role-name postinglens-db-idle-stop --assume-role-policy-document file://infra/policies/lambda-trust.json --tags Key=project,Value=postinglens
$IdlePolicy = Join-Path $env:TEMP "postinglens-idle-stop-policy.json"
[IO.File]::WriteAllText($IdlePolicy, (Get-Content infra/policies/idle-stop-permissions.json -Raw).Replace("{{REGION}}", $Region).Replace("{{ACCOUNT}}", $Account))
aws iam put-role-policy --role-name postinglens-db-idle-stop --policy-name postinglens-db-idle-stop --policy-document "file://$IdlePolicy"
Remove-Item $IdlePolicy
$IdleZip = Join-Path $env:TEMP "postinglens-idle-stop.zip"
Compress-Archive -Path infra/idle_stop/handler.py -DestinationPath $IdleZip -Force
$IdleRoleArn = aws iam get-role --role-name postinglens-db-idle-stop --query Role.Arn --output text
aws lambda create-function --function-name postinglens-db-idle-stop --runtime python3.12 --architectures arm64 --handler handler.handler --role $IdleRoleArn --zip-file "fileb://$IdleZip" --timeout 30 --memory-size 128 --environment "Variables={DB_INSTANCE_ID=postinglens,IDLE_HOURS=2}" --tags project=postinglens --query State --output text
Remove-Item $IdleZip
aws lambda wait function-active-v2 --function-name postinglens-db-idle-stop
$IdleArn = aws lambda get-function --function-name postinglens-db-idle-stop --query Configuration.FunctionArn --output text
$RuleArn = aws events put-rule --name postinglens-db-idle-stop --schedule-expression "rate(15 minutes)" --tags Key=project,Value=postinglens --query RuleArn --output text
aws lambda add-permission --function-name postinglens-db-idle-stop --statement-id events --action lambda:InvokeFunction --principal events.amazonaws.com --source-arn $RuleArn
aws events put-targets --rule postinglens-db-idle-stop --targets "Id=idle-stop,Arn=$IdleArn"
aws lambda invoke --function-name postinglens-db-idle-stop "$env:TEMP\idle-stop.json"
Get-Content "$env:TEMP\idle-stop.json"
```

- The last two lines run one check by hand. Right after the database started it answers
  `"stopped": false` with "running for less than 2 h"; each run's answer is also a line
  `idle check` in the function's log group.
- If `create-function` says the role cannot be assumed, IAM has not caught up with the new role
  yet: wait ten seconds and run it again.
- After a change to `handler.py`: `Compress-Archive` again, then
  `aws lambda update-function-code --function-name postinglens-db-idle-stop --zip-file "fileb://$IdleZip"`.
  The deploy pipeline does not update this function.
- To change the idle time: `aws lambda update-function-configuration --function-name postinglens-db-idle-stop --environment "Variables={DB_INSTANCE_ID=postinglens,IDLE_HOURS=4}"`.
  To pause the stop: `aws events disable-rule --name postinglens-db-idle-stop`
  (`enable-rule` turns it back on).

## Updating the code

The frontend deploys the same way, from the `web` job, whenever something under `frontend/`
changed since the build that is live (step 12).

The pipeline (step 10) deploys every merge to `main` that changes what the image is built from
(the files `.dockerignore` lets in, the Dockerfile and `.dockerignore` itself); a commit that
changes only docs, tests, eval or infra files is skipped and the live version stays. The Actions
tab's "Run workflow" on the Deploy workflow always deploys `main`. The same steps from PowerShell, if the pipeline is
not available:

```powershell
cmd /c "aws ecr get-login-password | docker --config $EcrConfig login --username AWS --password-stdin $Registry"
$Tag = git rev-parse --short=12 HEAD
docker build --target lambda --platform linux/amd64 --provenance=false --sbom=false -t "${Repo}:$Tag" .
docker --config $EcrConfig push "${Repo}:$Tag"
aws lambda update-function-code --function-name postinglens --image-uri "${Repo}:$Tag"
aws lambda wait function-updated-v2 --function-name postinglens
$Version = aws lambda publish-version --function-name postinglens --description $Tag --query Version --output text
aws lambda wait published-version-active --function-name postinglens --qualifier $Version
[IO.File]::WriteAllText("$env:TEMP\migrate.json", '{"action":"migrate"}')
aws lambda invoke --function-name postinglens --qualifier $Version --cli-binary-format raw-in-base64-out --cli-read-timeout 180 --payload "file://$env:TEMP\migrate.json" "$env:TEMP\migrate-out.json"
Get-Content "$env:TEMP\migrate-out.json"
aws lambda update-alias --function-name postinglens --name live --function-version $Version
```

- `migrate-out.json` should say `"status": "ok"` with the newest revision. Anything else (or a
  `FunctionError` in the invoke's output): stop there, the alias still serves the old version.
- To go back to an earlier version:
  `aws lambda update-alias --function-name postinglens --name live --function-version <n>`
  (`aws lambda list-versions-by-function --function-name postinglens` lists them, with the
  commit in the description). Only versions whose image ECR still keeps (the 10 newest) can run.

## Starting and stopping the database by hand

Stopped, only the database's storage and backups are billed. Step 13 stops it automatically,
and a deploy starts it; by hand:

```powershell
aws rds start-db-instance --db-instance-identifier postinglens
aws rds stop-db-instance --db-instance-identifier postinglens
```

Starting takes 5 to 10 minutes (`aws rds wait db-instance-available --db-instance-identifier postinglens`).
AWS starts a stopped instance again by itself after 7 days; the idle stop turns it off again
two hours later.

## Costs

Rough monthly prices; they vary a little by region and are checked against the AWS Budget
(0.1).

| Resource | Running all month | Notes |
|---|---|---|
| RDS `db.t4g.micro` | ~$11.70 | stopped: $0 |
| RDS storage, 20 GB gp3 | ~$2.30 | also while stopped |
| Public IPv4 address of RDS | ~$3.65 | ADR-023 |
| Secrets Manager, 2 secrets | $0.80 | `postinglens/app` and the RDS master secret |
| ECR, up to 10 images | < $0.50 | shared layers are stored once |
| Lambda, S3, CloudWatch Logs | ~$0 | at demo traffic, within the free tiers |
| CloudFront, its function, the frontend bucket | ~$0 | CloudFront's always-free tier (1 TB out, 10 M requests, 2 M function runs a month); the bucket holds under 1 MB |
| Idle stop: its function and the 15-minute rule | ~$0 | about 2,900 runs and metric reads a month, within the Lambda and CloudWatch free tiers |
| CloudWatch metrics, dashboard, alarm; SNS email | ~$0 | up to 8 custom metrics, 1 dashboard and 1 alarm are within the free tier (10, 3, 10); Logs Insights widgets scan a few MB per view |
| **Total** | **~$18.50** | about $7 with the database stopped, which step 13 makes the usual case |

## Teardown

Removes everything above, in an order where nothing is still in use when it is deleted. Run the
[session variables](#0-session-variables) first.

```powershell
aws events remove-targets --rule postinglens-db-idle-stop --ids idle-stop
aws events delete-rule --name postinglens-db-idle-stop
aws lambda delete-function --function-name postinglens-db-idle-stop
aws logs delete-log-group --log-group-name /aws/lambda/postinglens-db-idle-stop
aws iam delete-role-policy --role-name postinglens-db-idle-stop --policy-name postinglens-db-idle-stop
aws iam delete-role --role-name postinglens-db-idle-stop
aws iam delete-role-policy --role-name postinglens-deploy --policy-name postinglens-deploy-web
$Dist = (aws cloudfront get-distribution-config --id $DistributionId --output json) -join "`n" | ConvertFrom-Json
$Dist.DistributionConfig.Enabled = $false
$DistFile = Join-Path $env:TEMP "postinglens-distribution.json"
[IO.File]::WriteAllText($DistFile, ($Dist.DistributionConfig | ConvertTo-Json -Depth 20 -Compress))
aws cloudfront update-distribution --id $DistributionId --if-match $Dist.ETag --distribution-config "file://$DistFile" --query Distribution.Status
Remove-Item $DistFile
aws cloudfront wait distribution-deployed --id $DistributionId
aws cloudfront delete-distribution --id $DistributionId --if-match (aws cloudfront get-distribution --id $DistributionId --query ETag --output text)
aws cloudfront delete-function --name postinglens-spa --if-match (aws cloudfront describe-function --name postinglens-spa --query ETag --output text)
$HeadersId = aws cloudfront list-response-headers-policies --type custom --query "ResponseHeadersPolicyList.Items[?ResponseHeadersPolicy.ResponseHeadersPolicyConfig.Name=='postinglens-web'].ResponseHeadersPolicy.Id | [0]" --output text
aws cloudfront delete-response-headers-policy --id $HeadersId --if-match (aws cloudfront get-response-headers-policy --id $HeadersId --query ETag --output text)
$OacId = aws cloudfront list-origin-access-controls --query "OriginAccessControlList.Items[?Name=='postinglens-web'].Id | [0]" --output text
aws cloudfront delete-origin-access-control --id $OacId --if-match (aws cloudfront get-origin-access-control --id $OacId --query ETag --output text)
aws s3 rb "s3://$WebBucket" --force
aws cloudwatch delete-alarms --alarm-names postinglens-5xx
aws cloudwatch delete-dashboards --dashboard-names postinglens
aws sns delete-topic --topic-arn (aws sns list-topics --query "Topics[?ends_with(TopicArn, ':postinglens-alarms')].TopicArn | [0]" --output text)
aws iam delete-role-policy --role-name postinglens-deploy --policy-name postinglens-deploy
aws iam delete-role --role-name postinglens-deploy
aws iam delete-open-id-connect-provider --open-id-connect-provider-arn "arn:aws:iam::${Account}:oidc-provider/token.actions.githubusercontent.com"
aws lambda delete-function --function-name postinglens
aws logs delete-log-group --log-group-name /aws/lambda/postinglens
aws iam delete-role-policy --role-name postinglens-lambda --policy-name postinglens-lambda
aws iam delete-role --role-name postinglens-lambda
aws secretsmanager delete-secret --secret-id postinglens/app --force-delete-without-recovery
aws s3 rb "s3://$Bucket" --force
aws rds modify-db-instance --db-instance-identifier postinglens --no-deletion-protection --apply-immediately
aws rds delete-db-instance --db-instance-identifier postinglens --skip-final-snapshot --delete-automated-backups
aws rds wait db-instance-deleted --db-instance-identifier postinglens
aws rds delete-db-parameter-group --db-parameter-group-name postinglens-pg17
aws ec2 delete-security-group --group-id (aws ec2 describe-security-groups --filters Name=group-name,Values=postinglens-db --query "SecurityGroups[0].GroupId" --output text)
aws logs delete-log-group --log-group-name /aws/rds/instance/postinglens/postgresql
aws ecr delete-repository --repository-name postinglens --force
aws resourcegroupstaggingapi get-resources --tag-filters Key=project,Values=postinglens --query "ResourceTagMappingList[].ResourceARN"
aws iam list-roles --query "Roles[?contains(RoleName, 'postinglens')].RoleName"
aws cloudfront list-distributions --query "DistributionList.Items[?contains(Origins.Items[0].DomainName, 'postinglens')].Id"
aws cloudfront list-functions --query "FunctionList.Items[?Name=='postinglens-spa'].Name"
aws cloudwatch list-dashboards --dashboard-name-prefix postinglens --query "DashboardEntries[].DashboardName"
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'postinglens')].FunctionName"
aws logs describe-log-groups --query "logGroups[?contains(logGroupName, 'postinglens')].logGroupName"
```

- The alias, the versions, the Function URL and its permissions go with the function; the
  metric filters go with the log group; the RDS master secret goes with the instance. Metrics
  already published cannot be deleted; CloudWatch drops them after 15 months.
- A CloudFront distribution can be deleted only once it is disabled and that change has
  reached every edge location: the `wait` between the two takes a few minutes.
- Skip `delete-open-id-connect-provider` if the provider was there before step 10 (another
  project's workflows use it).
- To keep the data, replace `--skip-final-snapshot` with
  `--final-db-snapshot-identifier postinglens-final` (a snapshot is billed for its storage until
  deleted).
- The last seven commands should each print `[]`. The tagging API sees only tagged resources in
  this region; IAM, CloudFront and dashboards are global or untagged, hence the other six. The
  tagging API can lag a few minutes behind deletions, so an ARN listed right after might still
  be on its way out; run it again later.
- The AWS Budget (step 0.1) is for the whole account and stays.
- Checked without deleting anything (2026-12-14): every resource of the project
  appears above, each command's operation and options exist in the AWS CLI, and each lookup
  finds exactly its resource. The real run is for when the project is retired.
