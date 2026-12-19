# Infrastructure

`template.yaml` is generated from the Lambda route tables by `python scripts/gen_template.py`
(re-run it whenever you add a route). It creates: Cognito user pool + app client + `SuperAdmins`
group, a single DynamoDB table (+GSI1), a private S3 bucket for payment proofs, an SNS topic,
one Lambda per domain (Python 3.13), an API Gateway REST API with a Cognito authorizer and
throttling, and a daily EventBridge reminder job.

Deploy: see `docs/deployment_guide.md`. Quick version:

    cd infrastructure
    sam build
    sam deploy --guided
