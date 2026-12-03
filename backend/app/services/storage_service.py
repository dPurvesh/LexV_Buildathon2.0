import json
import os
from datetime import timedelta
from typing import Any, BinaryIO

from fastapi import HTTPException
from minio import Minio
from minio.error import S3Error


def storage_provider() -> str:
    """Return active storage backend: 'aws_s3' or 'minio' (default)."""
    return os.environ.get("STORAGE_PROVIDER", "minio").strip().lower()


def is_aws_s3() -> bool:
    return storage_provider() == "aws_s3"


def get_bucket_name() -> str:
    if is_aws_s3():
        return os.environ.get("S3_BUCKET_NAME", "evidence-vault")
    return os.environ.get("MINIO_BUCKET", "evidence-vault")


def _minio_client() -> Minio:
    endpoint = os.environ.get("MINIO_ENDPOINT", "minio:9000")
    return Minio(
        endpoint,
        access_key=os.environ.get("MINIO_ACCESS_KEY", "minio_admin"),
        secret_key=os.environ.get("MINIO_SECRET_KEY", "minio_secure_password"),
        secure=os.environ.get("MINIO_SECURE", "false").lower() == "true",
    )


def _minio_presign_client() -> Minio:
    endpoint = os.environ.get("MINIO_PUBLIC_ENDPOINT", "localhost:9000")
    return Minio(
        endpoint,
        access_key=os.environ.get("MINIO_ACCESS_KEY", "minio_admin"),
        secret_key=os.environ.get("MINIO_SECRET_KEY", "minio_secure_password"),
        secure=os.environ.get("MINIO_PUBLIC_SECURE", "false").lower() == "true",
        region=os.environ.get("MINIO_REGION", "us-east-1"),
    )


def _s3_client():
    import boto3

    return boto3.client("s3", region_name=os.environ.get("AWS_REGION", "ap-south-1"))


def upload_stream(
    object_key: str,
    stream: BinaryIO,
    content_type: str = "application/octet-stream",
    metadata: dict[str, str] | None = None,
) -> None:
    """Upload a binary stream to either Amazon S3 (Object Lock) or local MinIO WORM."""
    bucket = get_bucket_name()
    clean_meta = {str(k).lower(): str(v) for k, v in (metadata or {}).items() if v is not None}

    if is_aws_s3():
        try:
            payload = stream.read()
            _s3_client().put_object(
                Bucket=bucket,
                Key=object_key,
                Body=payload,
                ContentType=content_type,
                Metadata=clean_meta,
            )
            return
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Amazon S3 upload failed: {exc}") from exc

    try:
        _minio_client().put_object(
            bucket,
            object_key,
            stream,
            length=-1,
            part_size=10 * 1024 * 1024,
            content_type=content_type,
            metadata=clean_meta or None,
        )
    except S3Error as error:
        raise HTTPException(status_code=502, detail=f"MinIO upload failed: {error.code}") from error


def download_bytes(object_key: str) -> bytes:
    """Download an evidence object's bytes from Amazon S3 or local MinIO."""
    bucket = get_bucket_name()

    if is_aws_s3():
        resp = _s3_client().get_object(Bucket=bucket, Key=object_key)
        body = resp["Body"]
        try:
            return body.read()
        finally:
            body.close()

    response = _minio_client().get_object(bucket, object_key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def download_to_file(object_key: str, destination_path: str) -> None:
    """Stream an evidence object to a local file path for AI worker processing."""
    bucket = get_bucket_name()

    if is_aws_s3():
        _s3_client().download_file(bucket, object_key, destination_path)
        return

    response = _minio_client().get_object(bucket, object_key)
    try:
        with open(destination_path, "wb") as destination:
            for chunk in response.stream(1024 * 1024):
                destination.write(chunk)
    finally:
        response.close()
        response.release_conn()


def delete_object(object_key: str) -> None:
    """Best-effort cleanup used only when client/server SHA-256 verification fails."""
    bucket = get_bucket_name()
    try:
        if is_aws_s3():
            _s3_client().delete_object(Bucket=bucket, Key=object_key)
        else:
            _minio_client().remove_object(bucket, object_key)
    except Exception:
        pass


def generate_presigned_url(
    object_key: str,
    expiry_minutes: int,
    disposition: str,
    filename: str,
    content_type: str = "application/octet-stream",
) -> str:
    """Generate a time-limited presigned GET URL via Amazon S3 or local MinIO."""
    bucket = get_bucket_name()
    disposition_header = f'{disposition}; filename="{filename}"'

    if is_aws_s3():
        try:
            return _s3_client().generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": bucket,
                    "Key": object_key,
                    "ResponseContentDisposition": disposition_header,
                    "ResponseContentType": content_type,
                },
                ExpiresIn=expiry_minutes * 60,
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Unable to create S3 share URL: {exc}") from exc

    try:
        return _minio_presign_client().presigned_get_object(
            bucket,
            object_key,
            expires=timedelta(minutes=expiry_minutes),
            response_headers={
                "response-content-disposition": disposition_header,
                "response-content-type": content_type,
            },
        )
    except S3Error as error:
        raise HTTPException(status_code=502, detail=f"Unable to create secure share URL: {error.code}") from error


def publish_tamper_event(
    case_number: str,
    title: str,
    sha256_hash: str,
    tamper_score: float,
    changed_pixels_ratio: float = 0.0,
    event_type: str = "TAMPERED_VERIFICATION_DETECTED",
) -> None:
    """Publish a forensic notification event to Amazon EventBridge when running in AWS S3 mode."""
    if not is_aws_s3():
        return

    try:
        import boto3

        events = boto3.client("events", region_name=os.environ.get("AWS_REGION", "ap-south-1"))
        detail: dict[str, Any] = {
            "event_type": event_type,
            "case_number": case_number,
            "title": title,
            "sha256_hash": sha256_hash,
            "tamper_score": tamper_score,
            "changed_pixels_ratio": changed_pixels_ratio,
        }
        events.put_events(
            Entries=[
                {
                    "Source": "lexvault.forensics",
                    "DetailType": "INTAKE_TAMPER_FLAGGED",
                    "Detail": json.dumps(detail),
                }
            ]
        )
    except Exception as exc:
        print(f"EventBridge tamper dispatch warning: {exc}")
