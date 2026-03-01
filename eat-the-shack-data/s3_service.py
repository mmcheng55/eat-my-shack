"""S3 storage helper for PDF uploads."""

import os
from dataclasses import dataclass

import boto3
from botocore.client import BaseClient


@dataclass
class S3Storage:
    bucket: str
    client: BaseClient

    @classmethod
    def from_env(cls) -> "S3Storage":
        bucket = os.getenv("AWS_S3_BUCKET")
        if not bucket:
            raise ValueError("AWS_S3_BUCKET is required")

        region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION")
        client = boto3.client("s3", region_name=region)
        return cls(bucket=bucket, client=client)

    def upload_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )

    def download_bytes(self, key: str) -> bytes:
        """Download file from S3 as bytes."""
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()
