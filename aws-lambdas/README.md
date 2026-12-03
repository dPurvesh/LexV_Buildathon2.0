# LEXVAULT AWS Lambda Functions (Python 3.12 — Zero External Dependencies)

All 4 functions rely strictly on the Python 3.12 standard library and AWS-provided `boto3`:

| File | AWS Lambda Function Name | Trigger | Required Env Vars |
| :--- | :--- | :--- | :--- |
| `worm_exif_auditor.py` | `lexvault-worm-exif-auditor` | S3 `s3:ObjectCreated:*` | *(none)* |
| `tamper_alert_dispatcher.py` | `lexvault-tamper-alert-dispatcher` | EventBridge (`lexvault.forensics` / `INTAKE_TAMPER_FLAGGED`) | `SNS_TOPIC_ARN` |
| `section65b_dossier_presigner.py` | `lexvault-section65b-dossier-presigner` | API Gateway `POST /lambda/presign-dossier` | `S3_BUCKET_NAME` |
| `mst_mainnet_watchdog.py` | `lexvault-mst-mainnet-watchdog` | EventBridge Schedule (`rate(15 minutes)`) | `SNS_TOPIC_ARN`, `RELAYER_ADDRESS`, `RPC_URL` |
