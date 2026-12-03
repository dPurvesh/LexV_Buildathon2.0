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
