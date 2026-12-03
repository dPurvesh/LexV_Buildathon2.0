import json
import os


def load_aws_secrets() -> bool:
    """Load runtime secrets from AWS Secrets Manager when AWS_SECRET_NAME is configured.

    Preserves local Docker Compose / .env compatibility by acting as a no-op
    when AWS_SECRET_NAME is unset. Existing environment variables take precedence.
    """
    secret_name = os.environ.get("AWS_SECRET_NAME", "").strip()
    if not secret_name:
        return False

    try:
        import boto3
    except ImportError:
        print("AWS_SECRET_NAME is set, but boto3 is not installed; skipping Secrets Manager.")
        return False

    region = os.environ.get("AWS_REGION", "ap-south-1")
    try:
        client = boto3.client("secretsmanager", region_name=region)
        response = client.get_secret_value(SecretId=secret_name)
        secret_str = response.get("SecretString")
        if not secret_str:
            return False
        secrets = json.loads(secret_str)
        loaded_count = 0
        for key, value in secrets.items():
            if value is not None and key not in os.environ:
                os.environ[key] = str(value)
                loaded_count += 1
        print(f"Loaded {loaded_count} secret(s) from AWS Secrets Manager ({secret_name}).")
        return True
    except Exception as exc:
        print(f"AWS Secrets Manager load warning ({secret_name}): {exc}")
        return False
