# LEXVAULT: Master AWS Cloud Deployment Blueprint & Antigravity Execution Runbook

**Project:** LEXVAULT — AI-Powered Legal Evidence Management & Forensic Integrity System  
**Target Cloud:** Amazon Web Services (10 Core Services + 4 Zero-Dependency Python Lambdas)  
**Blockchain Settlement:** Live MST Mainnet (`Chain ID: 4646` | Smart Contract: `0x62ae3A34D97895EC7f353F0F8AC44ac4B2260c7e` | RPC: `https://mariorpc.mstblockchain.com/`)  
**AWS Account ID:** `323198192103` | **IAM Admin User:** `purveshop`  
**Flagship Isolation Rule:** All AWS cloud adaptations MUST occur strictly on a dedicated Git branch (`aws-deployment`). The `main` branch MUST remain 100% untouched for local Docker Compose execution (`PostgreSQL + MinIO + FastAPI + Next.js`).

---

## 1. System Context & Why This Architecture Wins Evaluation

LEXVAULT resolves digital evidence tampering, broken chains of custody, and Section 65B / BSA 2023 judicial admissibility challenges by combining:
1. **Zero-Trust Client & Server Dual-Hashing:** Browser-side Web Crypto API (`SHA-256`) verified against streaming server-side `SHA-256` before vault entry.
2. **Immutable WORM Storage:** Hardware-enforced Write-Once-Read-Many storage preventing even root administrators from deleting or altering evidence.
3. **Public Blockchain Anchoring:** Immutable timestamping and custody transfer events (`EvidenceRegistered`, `CustodyTransferred`) on **MST Mainnet (`Chain ID: 4646`)**.
4. **Multi-Modal Forensic & AI Engine:**
   - **OpenAI CLIP (`ViT-B/32`):** 512-dimensional multimodal semantic embeddings stored in PostgreSQL `pgvector` (HNSW cosine index).
   - **`faster-whisper` (`int8`):** Word-level timestamped forensic speech transcription for audio/video.
   - **OpenCV ELA + `imagehash` (pHash) + Direct Red Tamper Localization:** Detects pixel manipulation, compression discontinuities, bounding box anomaly coordinates, and altered pixel ratios.
   - **PDF Clause Diff Engine (`pypdf` + `difflib`):** Highlights inserted (`+`) and deleted (`-`) legal clauses.
   - **On-Spot Crime Scene Shutter & EXIF Forensics:** Captures GPS coordinates, Google Maps Satellite pinpoints, and flags stripped/edited camera EXIF metadata.
   - **Section 65B / BSA § 63 Court Dossier Generator (`ReportLab`):** Produces cryptographically verified PDF certificates with embedded MSTScan QR codes.

### Cloud Architecture Design Justification (Compute Right-Sizing)
* **Stateful ML Inference $\rightarrow$ Amazon ECS Fargate (`2 vCPU / 4 GB RAM`):** PyTorch, CLIP, `faster-whisper`, OpenCV, and ReportLab stay warm inside a container with 4 GB RAM—preventing the 30-second cold starts and memory crashes that happen when ML models are forced into AWS Lambda.
* **Stateless Event-Driven Security & Watchdogs $\rightarrow$ AWS Lambda (4 Functions):** Pure Python 3.12 (`boto3` + standard library only—zero external layers) handles S3 WORM audits, SNS tamper alerts, Section 65B presigned URL generation, and 15-minute MST Mainnet gas checks.

---

## 2. Final Locked-In AWS Service Inventory (10 Services + 4 Lambdas)

| # | AWS Service | Replaces / Connects To | Role & Exact Configuration |
| :--- | :--- | :--- | :--- |
| **1** | **Amazon S3 (Object Lock)** | MinIO (`evidence-vault`) | Immutable WORM vault in **`COMPLIANCE` mode** with **`1-day` default retention** (ensures `AccessDenied` deletion proof during demo while allowing clean bucket deletion post-viva). |
| **2** | **Amazon RDS (PostgreSQL 16)** | Local PostgreSQL + `pgvector` | `db.t3.micro` instance in private subnet with `pgvector` extension (`vector(512)` HNSW index + append-only `custody_history` trigger). |
| **3** | **Amazon ECR** | Local Docker Image Cache | Private container registry hosting `lexvault-backend` (FastAPI + PyTorch + CLIP + Whisper + OpenCV + ReportLab). |
| **4** | **Amazon ECS (Fargate)** | `backend` Container | Runs FastAPI API and background AI worker (`2 vCPU / 4 GB RAM`, port `8000`). |
| **5** | **Amazon API Gateway (HTTP API)** | Local `http://localhost:8000` | Provides instant `https://` termination in front of ECS Fargate so HTTPS Amplify does not block requests due to browser Mixed-Content rules. |
| **6** | **AWS Amplify** | `frontend` Container / Render | Builds and hosts Next.js 15 Glassmorphism Command Center from the `aws-deployment` Git branch over HTTPS. |
| **7** | **AWS Lambda (4 Functions)** | Serverless Event Hooks | 1. `lexvault-worm-exif-auditor` · 2. `lexvault-tamper-alert-dispatcher` · 3. `lexvault-section65b-dossier-presigner` · 4. `lexvault-mst-mainnet-watchdog` |
| **8** | **Amazon EventBridge** | Cron & Event Bus | Triggers `lexvault-mst-mainnet-watchdog` every 15 minutes and routes `INTAKE_TAMPER_FLAGGED` events to SNS. |
| **9** | **AWS Secrets Manager** | `.env` Credentials | Securely injects `DATABASE_URL`, `WALLET_PRIVATE_KEY`, and `CONTRACT_ADDRESS` into ECS Fargate at runtime. |
| **10** | **Amazon SNS + CloudWatch** | Alerts & Unified Logs | SNS emails investigators on tamper breaches or low `MSTC` gas; CloudWatch centralizes all ECS and Lambda logs. |

```text
[ Next.js 15 Client on AWS Amplify (HTTPS) ]
   │  • Browser WebCrypto SHA-256 + On-Spot GPS Camera Shutter
   ▼
[ Amazon API Gateway (HTTP API - HTTPS) ] ───────────► [ Lambda 3: Section 65B Presigner ]
   │
   ▼
[ FastAPI Backend on ECS Fargate (2 vCPU / 4 GB) ] ◄── [ AWS Secrets Manager ]
   │         │               │
   │         │               └────────────────────────► [ MST Mainnet (Chain ID 4646) ]
   │         │                                            (0x62ae3A... Smart Contract)
   │         ▼
   │   [ Amazon S3 (Object Lock WORM) ] ──(S3 Event)──► [ Lambda 1: WORM & EXIF Auditor ]
   │
   ├──► [ Amazon RDS PostgreSQL 16 + pgvector ]
   │     (Metadata, Append-Only Custody History, 512-d CLIP Vectors)
   │
   ├──(Tamper Event)──► [ EventBridge ] ──────────────► [ Lambda 2: Tamper Alert ] ──► [ Amazon SNS ]
   └──(Cron 15m)──────► [ EventBridge ] ──────────────► [ Lambda 4: MST Watchdog ] ──► [ Amazon SNS ]
                                                                   │
                                                         [ Amazon CloudWatch ]
```

---

## 3. Phase 0: Pre-Deployment Guardrails (Local Machine)

1. **Confirm Billing Safeguard:** Verify your **$1.00 Zero-Spend Budget** in AWS Billing & Cost Management has your email confirmed.
2. **Isolate Flagship Codebase on Git:**
   ```powershell
   Set-Location "C:\Users\osmpu\Downloads\SEM5\eri new"
   git status
   git checkout -b aws-deployment
   git push -u origin aws-deployment
   ```
3. **Create Temporary CLI Access Key (For Local Docker Push to ECR):**
   * In AWS Console $\rightarrow$ **IAM $\rightarrow$ Users $\rightarrow$ `purveshop` $\rightarrow$ Security credentials $\rightarrow$ Create access key (CLI)**.
   * Run in PowerShell:
     ```powershell
     aws configure
     # Enter Access Key ID, Secret Access Key, Default region (e.g., ap-south-1), Default output (json)
     aws sts get-caller-identity
     ```

---

## 4. Phase 1: Core Storage, Secrets, Notifications & Database

### Step 1.1: Launch Amazon RDS PostgreSQL 16 (Start First — Takes ~10 Mins)
1. Open **Amazon RDS $\rightarrow$ Create database $\rightarrow$ Standard create $\rightarrow$ PostgreSQL (16.x)**.
2. **Templates:** `Free tier` (`db.t3.micro`, 20 GB GP2 storage).
3. **Settings:**
   * DB instance identifier: `lexvault-db`
   * Master username: `forensic_admin`
   * Master password: `<STRONG_DB_PASSWORD>`
4. **Connectivity & Additional Configuration:**
   * Set **Public access: Yes** temporarily ONLY so you can run the initial schema migration from your PC (switch to **No** right after migration).
   * Initial database name: `evidence_db`
5. Once status becomes **Available**, copy the **Endpoint** and run:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
   Then run the full SQL script in `backend/migrations/001_initial_schema.sql` to create `evidence`, `custody_history` (with the append-only trigger), and `evidence_ai_index` (with HNSW cosine index).

### Step 1.2: Create Amazon S3 Bucket with Object Lock (WORM)
1. Open **Amazon S3 $\rightarrow$ Create bucket**.
2. **Bucket name:** `lexvault-evidence-vault-323198192103` (globally unique).
3. **Block Public Access:** Keep **Block all public access** checked.
4. **Bucket Versioning:** Enable (mandatory for Object Lock).
5. **Advanced settings $\rightarrow$ Object Lock:** Select **Enable** and check the acknowledgement box. Click **Create bucket**.
6. Open the bucket $\rightarrow$ **Properties $\rightarrow$ Object Lock $\rightarrow$ Edit**:
   * Default retention: **Enable**
   * Default retention mode: **Compliance**
   * Default retention period: **`1` Days** *(CRITICAL: Do NOT use 365 days on AWS, or AWS will block bucket deletion after your viva).*

### Step 1.3: Create AWS Secrets Manager Secret
1. Open **AWS Secrets Manager $\rightarrow$ Store a new secret $\rightarrow$ Other type of secret**.
2. Enter Key/Value pairs:
   * `DATABASE_URL`: `postgresql://forensic_admin:<STRONG_DB_PASSWORD>@<RDS_ENDPOINT>:5432/evidence_db`
   * `S3_BUCKET_NAME`: `lexvault-evidence-vault-323198192103`
   * `AWS_REGION`: `ap-south-1` *(use your active AWS region)*
   * `WEB3_RPC_URL`: `https://mariorpc.mstblockchain.com/`
   * `BLOCK_EXPLORER_URL`: `https://mstscan.com`
   * `CONTRACT_ADDRESS`: `0x62ae3A34D97895EC7f353F0F8AC44ac4B2260c7e`
   * `WALLET_PRIVATE_KEY`: `<YOUR_MST_MAINNET_RELAYER_PRIVATE_KEY>`
3. Secret name: `lexvault/prod/env` $\rightarrow$ Click **Store**.

### Step 1.4: Create Amazon SNS Topic for Forensic Alerts
1. Open **Amazon SNS $\rightarrow$ Topics $\rightarrow$ Create topic $\rightarrow$ Standard**.
2. Name: `lexvault-forensic-alerts` $\rightarrow$ Copy the **Topic ARN**.
3. Click **Create subscription** $\rightarrow$ Protocol: `Email` $\rightarrow$ Endpoint: `<YOUR_EMAIL>` $\rightarrow$ Click the confirmation link in your email inbox.

---

## 5. Phase 2: IAM Least-Privilege Roles

Create these roles in **IAM $\rightarrow$ Roles $\rightarrow$ Create role**:

### Role A: `LexVaultECSTaskRole` (Trusted entity: Elastic Container Service $\rightarrow$ Elastic Container Service Task)
Create and attach inline policy `LexVaultStorageAndSecretsPolicy` (allows S3 upload/read and Secrets Manager read, while explicitly denying S3 deletion):
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowEvidenceVaultReadWrite",
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:GetObjectRetention",
        "s3:PutObjectRetention",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::lexvault-evidence-vault-*",
        "arn:aws:s3:::lexvault-evidence-vault-*/*"
      ]
    },
    {
      "Sid": "ExplicitDenyEvidenceDeletion",
      "Effect": "Deny",
      "Action": [
        "s3:DeleteObject",
        "s3:DeleteObjectVersion",
        "s3:DeleteBucket"
      ],
      "Resource": [
        "arn:aws:s3:::lexvault-evidence-vault-*",
        "arn:aws:s3:::lexvault-evidence-vault-*/*"
      ]
    },
    {
      "Sid": "AllowSecretsRead",
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "arn:aws:secretsmanager:*:*:secret:lexvault/prod/env*"
    },
    {
      "Sid": "AllowEventBridgePublish",
      "Effect": "Allow",
      "Action": "events:PutEvents",
      "Resource": "*"
    }
  ]
}
```

### Role B: `LexVaultECSExecutionRole` (Trusted entity: Elastic Container Service Task)
Attach AWS managed policies:
* `AmazonECSTaskExecutionRolePolicy`
* `SecretsManagerReadWrite`

### Role C: `LexVaultLambdaExecutionRole` (Trusted entity: AWS Service $\rightarrow$ Lambda)
Attach AWS managed policy `AWSLambdaBasicExecutionRole` plus inline policy `LexVaultLambdaAuditAndAlertPolicy`:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:GetObjectRetention",
        "s3:HeadObject"
      ],
      "Resource": "arn:aws:s3:::lexvault-evidence-vault-*/*"
    },
    {
      "Effect": "Allow",
      "Action": "sns:Publish",
      "Resource": "arn:aws:sns:*:*:lexvault-forensic-alerts"
    }
  ]
}
```

---

## 6. Phase 3: Antigravity IDE Agent Execution Prompt (Code Adaptation on `aws-deployment` Branch)

Copy and paste this exact prompt into your **Antigravity IDE agent** so it adapts your backend and frontend cleanly without breaking local Docker compatibility on `main`:

```markdown
Role: Senior Cloud & Full-Stack Engineer.
Task: Adapt LEXVAULT for AWS cloud deployment strictly on the `aws-deployment` Git branch.

CRITICAL GUARDRAILS:
1. Verify `git branch` is `aws-deployment` before editing any file. Never touch `main`.
2. Preserve all existing API endpoints, database schemas, MST Mainnet (`Chain ID 4646`) contract logic (`0x62ae3A34D97895EC7f353F0F8AC44ac4B2260c7e`), CLIP embeddings, `faster-whisper` transcription, OpenCV ELA red-mask localization, PDF diffing, and Section 65B PDF generation.

BACKEND ADAPTATIONS (`backend/`):
1. Add `boto3` to `backend/requirements.txt` if not already present.
2. Create a storage abstraction layer (`backend/app/services/storage_service.py`) that supports both local MinIO (when `STORAGE_PROVIDER=minio`) and Amazon S3 (when `STORAGE_PROVIDER=aws_s3`):
   - In `aws_s3` mode, initialize `boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))` using the ECS IAM Task Role (no hardcoded AWS access keys).
   - When uploading objects via `put_object`, attach forensic metadata headers:
     `Metadata={"sha256": sha256_hash, "exif-warning": str(exif_warning), "case-number": case_number}`
     so the `lexvault-worm-exif-auditor` Lambda can audit uploads without extra dependencies.
   - For presigned URLs in `backend/app/api/v1/sharing.py` and forensic previews, use `s3_client.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": object_key, "ResponseContentDisposition": disposition}, ExpiresIn=expiry_minutes * 60)`.
3. Emit EventBridge Tamper Alerts:
   - Whenever `/api/v1/evidence/upload` or `/api/v1/evidence/verify` flags `is_tampered == True` (when `STORAGE_PROVIDER=aws_s3`), publish an event via `boto3.client("events").put_events(...)` with `Source="lexvault.forensics"`, `DetailType="INTAKE_TAMPER_FLAGGED"`, and JSON detail `{ "case_number", "title", "sha256_hash", "tamper_score", "changed_pixels_ratio" }`.
4. Update CORS in `backend/app/main.py` to allow `CORS_ORIGINS` from environment variables (supporting `https://*.amplifyapp.com` and `http://localhost:3000`).

FRONTEND ADAPTATIONS (`frontend/`):
1. Ensure all API calls read `process.env.NEXT_PUBLIC_API_URL` dynamically with no hardcoded `localhost:8000` fallbacks in production builds.
2. Verify `npm run build` passes cleanly in `frontend/`.
```

---

## 7. Phase 4: Build & Push Docker Image to ECR + Launch ECS Fargate + API Gateway

1. **Create ECR Repository & Push Image:**
   ```powershell
   $ACCOUNT_ID = "323198192103"
   $REGION = "ap-south-1"
   aws ecr create-repository --repository-name lexvault-backend --region $REGION
   aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"
   docker build -t lexvault-backend ./backend
   docker tag lexvault-backend:latest "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/lexvault-backend:latest"
   docker push "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/lexvault-backend:latest"
   ```
2. **Create ECS Fargate Cluster & Task Definition:**
   * Open **Amazon ECS $\rightarrow$ Clusters $\rightarrow$ Create cluster** (`lexvault-cluster`, Fargate).
   * Open **Task definitions $\rightarrow$ Create new task definition** (`lexvault-backend-task`):
     * Launch type: **AWS Fargate** | OS: `Linux/X86_64`
     * **CPU: `2 vCPU` | Memory: `4 GB`** *(Mandatory for PyTorch/CLIP/Whisper)*
     * Task role: `LexVaultECSTaskRole` | Execution role: `LexVaultECSExecutionRole`
     * Container name: `backend` | Image URI: `323198192103.dkr.ecr.ap-south-1.amazonaws.com/lexvault-backend:latest`
     * Port mapping: `8000` (TCP)
     * Environment variables: `STORAGE_PROVIDER=aws_s3`, `AWS_REGION=ap-south-1`, `CORS_ORIGINS=*`
     * Secrets (ValueFrom `arn:aws:secretsmanager:ap-south-1:323198192103:secret:lexvault/prod/env:<KEY>::`): `DATABASE_URL`, `S3_BUCKET_NAME`, `WEB3_RPC_URL`, `BLOCK_EXPLORER_URL`, `CONTRACT_ADDRESS`, `WALLET_PRIVATE_KEY`.
3. **Run ECS Service & Isolate RDS Security Group:**
   * Create ECS Service `lexvault-backend-svc` (Desired tasks = `1`, Public IP = `Enabled`, inbound TCP `8000` open).
   * Edit the RDS Security Group inbound rules to accept TCP `5432` **strictly from the ECS Service Security Group**, then set RDS **Public access = No**.
4. **Configure Amazon API Gateway (HTTPS Termination):**
   * Open **API Gateway $\rightarrow$ Create API $\rightarrow$ HTTP API**.
   * Add integration: **HTTP URI** pointing to `http://<ECS_TASK_PUBLIC_IP>:8000/{proxy}` with route `ANY /{proxy+}` and `$default` stage.
   * Verify `https://<API_GATEWAY_ID>.execute-api.<REGION>.amazonaws.com/api/v1/blockchain/status` returns `"connected": true` and `"chain_id": 4646`.

---

## 8. Phase 5: Deploy the 4 Zero-Dependency AWS Lambda Functions

Create all 4 functions in **AWS Lambda $\rightarrow$ Create function** using **Runtime: `Python 3.12`** and **Execution role: `LexVaultLambdaExecutionRole`**.

### Lambda 1: `lexvault-worm-exif-auditor`
* **Trigger:** Add Trigger $\rightarrow$ **S3** $\rightarrow$ Bucket: `lexvault-evidence-vault-323198192103` $\rightarrow$ Event type: `All object create events (s3:ObjectCreated:*)`.
```python
import json
import urllib.parse
import boto3

s3 = boto3.client("s3")

def lambda_handler(event, context):
    results = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        head = s3.head_object(Bucket=bucket, Key=key)
        metadata = head.get("Metadata", {})
        try:
            retention = s3.get_object_retention(Bucket=bucket, Key=key).get("Retention", {})
            worm_mode = retention.get("Mode", "NONE")
            retain_until = str(retention.get("RetainUntilDate", "N/A"))
        except Exception as exc:
            worm_mode = f"UNAVAILABLE ({exc})"
            retain_until = "N/A"

        audit_entry = {
            "event": "WORM_AND_EXIF_AUDIT",
            "bucket": bucket,
            "object_key": key,
            "size_bytes": head.get("ContentLength"),
            "worm_mode": worm_mode,
            "retain_until": retain_until,
            "sha256": metadata.get("sha256", "missing"),
            "exif_warning": metadata.get("exif-warning", "false"),
            "case_number": metadata.get("case-number", "unknown"),
        }
        print(json.dumps(audit_entry))
        results.append(audit_entry)

    return {"statusCode": 200, "body": json.dumps(results)}
```

### Lambda 2: `lexvault-tamper-alert-dispatcher`
* **Environment Variable:** `SNS_TOPIC_ARN` = `<YOUR_SNS_TOPIC_ARN>`
* **Trigger:** Add Trigger $\rightarrow$ **EventBridge (CloudWatch Events)** $\rightarrow$ Custom pattern:
  ```json
  { "source": ["lexvault.forensics"], "detail-type": ["INTAKE_TAMPER_FLAGGED"] }
  ```
```python
import json
import os
import boto3

sns = boto3.client("sns")
TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]

def lambda_handler(event, context):
    detail = event.get("detail", event)
    case_num = detail.get("case_number", "UNKNOWN")
    title = detail.get("title", "Untitled Evidence")
    score = detail.get("tamper_score", 0.0)
    changed_ratio = detail.get("changed_pixels_ratio", 0.0)
    sha256_hash = detail.get("sha256_hash", "N/A")

    message = (
        f"LEXVAULT FORENSIC INTEGRITY BREACH ALERT\n"
        f"========================================\n"
        f"Case Number   : {case_num}\n"
        f"Evidence Title: {title}\n"
        f"Tamper Score  : {score}\n"
        f"Altered Area  : {round(float(changed_ratio) * 100, 2)}%\n"
        f"SHA-256 Digest: {sha256_hash}\n"
        f"Action Taken  : Flagged is_tampered=TRUE & logged on MST Mainnet (4646).\n"
    )

    resp = sns.publish(
        TopicArn=TOPIC_ARN,
        Subject=f"[LEXVAULT TAMPER ALERT] Case {case_num} - Integrity Breach",
        Message=message,
    )
    print(json.dumps({"sns_message_id": resp["MessageId"], "case": case_num}))
    return {"statusCode": 200, "body": json.dumps({"dispatched": True})}
```

### Lambda 3: `lexvault-section65b-dossier-presigner`
* **Environment Variable:** `S3_BUCKET_NAME` = `lexvault-evidence-vault-323198192103`
* **Trigger:** Attach to API Gateway route `POST /lambda/presign-dossier` (or test directly in Lambda Console).
```python
import json
import os
import boto3

s3 = boto3.client("s3")
BUCKET = os.environ["S3_BUCKET_NAME"]

def lambda_handler(event, context):
    body = json.loads(event.get("body") or "{}") if isinstance(event.get("body"), str) else event
    object_key = body.get("object_key")
    is_tampered = bool(body.get("is_tampered", False))
    override = bool(body.get("override_tampered", False))
    expiry_minutes = min(max(int(body.get("expiry_minutes", 15)), 1), 60)

    if not object_key:
        return {"statusCode": 400, "body": json.dumps({"error": "object_key is required"})}

    if is_tampered and not override:
        return {
            "statusCode": 403,
            "body": json.dumps({"error": "Blocked: Cannot issue external link for tampered evidence"}),
        }

    url = s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": BUCKET,
            "Key": object_key,
            "ResponseContentDisposition": "inline",
        },
        ExpiresIn=expiry_minutes * 60,
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"presigned_url": url, "expires_in_minutes": expiry_minutes}),
    }
```

### Lambda 4: `lexvault-mst-mainnet-watchdog`
* **Environment Variables:** `SNS_TOPIC_ARN` = `<YOUR_SNS_TOPIC_ARN>`, `RELAYER_ADDRESS` = `<YOUR_RELAYER_ADDRESS>`, `RPC_URL` = `https://mariorpc.mstblockchain.com/`
* **Trigger:** Add Trigger $\rightarrow$ **EventBridge** $\rightarrow$ Schedule expression: `rate(15 minutes)`.
```python
import json
import os
import urllib.request
import boto3

sns = boto3.client("sns")
RPC_URL = os.environ.get("RPC_URL", "https://mariorpc.mstblockchain.com/")
RELAYER = os.environ.get("RELAYER_ADDRESS", "")
TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

def rpc_call(method, params):
    payload = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    req = urllib.request.Request(RPC_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode())["result"]

def lambda_handler(event, context):
    chain_id = int(rpc_call("eth_chainId", []), 16)
    latest_block = int(rpc_call("eth_blockNumber", []), 16)
    balance_mstc = None

    if RELAYER:
        wei = int(rpc_call("eth_getBalance", [RELAYER, "latest"]), 16)
        balance_mstc = round(wei / 1e18, 4)
        if balance_mstc < 0.5 and TOPIC_ARN:
            sns.publish(
                TopicArn=TOPIC_ARN,
                Subject="[LEXVAULT] Low MST Mainnet Relayer Gas Warning",
                Message=f"Relayer {RELAYER} balance is {balance_mstc} MSTC at block #{latest_block}.",
            )

    status = {
        "network": "MST Mainnet",
        "chain_id": chain_id,
        "latest_block": latest_block,
        "relayer_balance_mstc": balance_mstc,
    }
    print(json.dumps(status))
    return {"statusCode": 200, "body": json.dumps(status)}
```

---

## 9. Phase 6: Host Next.js 15 Frontend on AWS Amplify

1. Push all `aws-deployment` branch changes to GitHub (`git add . && git commit -m "feat: aws s3 and eventbridge integration" && git push`).
2. Open **AWS Amplify $\rightarrow$ Create new app $\rightarrow$ GitHub**.
3. Select your repository and pick branch **`aws-deployment`**.
4. Check **"My app is a monorepo"** and set root directory to `frontend`.
5. Under **Advanced settings $\rightarrow$ Environment variables**, add:
   * `NEXT_PUBLIC_API_URL`: `https://<API_GATEWAY_ID>.execute-api.<REGION>.amazonaws.com`
6. Click **Save and deploy**. Once deployed, open `https://aws-deployment.<APP_ID>.amplifyapp.com`.

---

## 10. Phase 7: Live AWS Viva Demo Checklist (5 Console Tabs to Show Evaluators)

1. **Amplify + ECS Fargate:** Upload an authentic evidence image on the live Amplify URL; show ECS Fargate metrics and live MST Mainnet (`Chain ID 4646`) transaction receipt on MSTScan.
2. **Amazon S3 Object Lock:** Open `lexvault-evidence-vault-323198192103` $\rightarrow$ click the uploaded file $\rightarrow$ **Properties** tab showing **Object Lock: Compliance Mode**, and attempt to delete it to demonstrate AWS `AccessDenied`.
3. **AWS Lambda + CloudWatch:** Open `lexvault-worm-exif-auditor` $\rightarrow$ **Monitor $\rightarrow$ View CloudWatch Logs** to show the automatic JSON audit log triggered on upload.
4. **Tamper Breach $\rightarrow$ EventBridge $\rightarrow$ SNS:** Drop a modified image into the Verification Dropzone (`PIN 2002` Forensic Lab), show the **Direct Red Tamper Highlight & OpenCV Bounding Boxes**, and show the live SNS tamper email alert in your inbox.
5. **RDS + Secrets Manager:** Show `lexvault-db` (`pgvector` active, private subnet) and `lexvault/prod/env` in Secrets Manager.

---

## 11. Phase 8: Cost-Control & Post-Viva Flagship Revert Plan

### Between Practice Runs & Evaluation Day (Zero Idle Burn)
* **ECS Fargate:** Open **ECS $\rightarrow$ `lexvault-cluster` $\rightarrow$ `lexvault-backend-svc` $\rightarrow$ Update service** $\rightarrow$ Set **Desired tasks = `0`** (`$0.00/hr` compute burn). Set back to `1` 10 minutes before your demo (update the API Gateway target IP if the new task gets a new public IP).
* **Amazon RDS:** Select `lexvault-db` $\rightarrow$ **Actions $\rightarrow$ Stop temporarily**.

### Complete Tear-Down & Revert to Local Flagship After Course Evaluation
1. **Restore Local Flagship Codebase (30 Seconds):**
   ```powershell
   git checkout main
   docker compose up -d
   ```
2. **Delete All AWS Cloud Resources:**
   * Delete ECS Service & Cluster (`lexvault-cluster`), ECR repository (`lexvault-backend`), Amplify app, API Gateway HTTP API, all 4 Lambda functions, EventBridge rules, and SNS topic.
   * Delete RDS instance `lexvault-db` (uncheck *Create final snapshot*).
   * Schedule deletion for `lexvault/prod/env` in AWS Secrets Manager.
   * Once the 1-day Object Lock retention timer expires, empty and delete `lexvault-evidence-vault-323198192103`.
   * Delete your temporary CLI Access Key in **IAM $\rightarrow$ Users $\rightarrow$ `purveshop` $\rightarrow$ Security credentials**.