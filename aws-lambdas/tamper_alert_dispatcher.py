import json
import os
import boto3

sns = boto3.client("sns")
TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]


def lambda_handler(event, context):
    detail = event.get("detail", event)
    event_type = detail.get("event_type", "TAMPERED_VERIFICATION_DETECTED")
    case_num = detail.get("case_number", "UNKNOWN")
    title = detail.get("title", "Untitled Evidence")
    score = detail.get("tamper_score", 0.0)
    changed_ratio = detail.get("changed_pixels_ratio", 0.0)
    sha256_hash = detail.get("sha256_hash", "N/A")

    if event_type == "CLEAN_INGESTION_ANCHORED":
        subject = f"[LEXVAULT CLEAN INGESTION] Case {case_num} - Evidence Anchored"
        header = "LEXVAULT CLEAN EVIDENCE INGESTION CONFIRMED"
        action = "Authentic file sealed in S3 WORM Vault & anchored on MST Mainnet (4646)."
    elif event_type == "TAMPERED_INGESTION_DETECTED":
        subject = f"[LEXVAULT TAMPERED INGESTION] Case {case_num} - Intake Breach"
        header = "LEXVAULT TAMPERED INGESTION DETECTED"
        action = "Flagged is_tampered=TRUE at intake, WORM locked & logged on MST Mainnet (4646)."
    else:
        subject = f"[LEXVAULT TAMPERED VERIFICATION] Case {case_num} - Integrity Breach"
        header = "LEXVAULT TAMPERED VERIFICATION DETECTED"
        action = "Verification Dropzone detected manipulation vs registered vault baseline."

    message = (
        f"{header}\n"
        f"{'=' * len(header)}\n"
        f"Event Type    : {event_type}\n"
        f"Case Number   : {case_num}\n"
        f"Evidence Title: {title}\n"
        f"Tamper Score  : {score}\n"
        f"Altered Area  : {round(float(changed_ratio) * 100, 2)}%\n"
        f"SHA-256 Digest: {sha256_hash}\n"
        f"Action Taken  : {action}\n"
    )

    resp = sns.publish(
        TopicArn=TOPIC_ARN,
        Subject=subject,
        Message=message,
    )
    print(json.dumps({"sns_message_id": resp["MessageId"], "event_type": event_type, "case": case_num}))
    return {"statusCode": 200, "body": json.dumps({"dispatched": True, "event_type": event_type})}
