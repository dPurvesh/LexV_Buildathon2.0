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
