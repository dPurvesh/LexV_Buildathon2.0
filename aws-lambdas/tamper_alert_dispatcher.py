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
