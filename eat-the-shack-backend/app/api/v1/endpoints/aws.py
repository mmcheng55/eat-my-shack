"""
AWS utility endpoints.
"""
import uuid

import boto3
from fastapi import APIRouter, Depends, HTTPException, status
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError, PartialCredentialsError
from app.api import deps
from app.core.config import settings
from app.schemas.aws import S3BucketInfo, S3PresignedInfo

router = APIRouter(prefix="/aws", tags=["aws"])


@router.get("/bucket/presigned/for_upload", response_model=S3PresignedInfo)
async def get_s3_bucket_presigned_for_upload(
    current_user=Depends(deps.get_current_user),
    content_type: str = "application/pdf",
) -> S3PresignedInfo:
    print(content_type)
    """
    Return a temporary presigned URL for uploading an object to the S3 bucket.
    - Authenticated users only
    - Generates a random key under `uploads/` with .pdf extension by default
    - Expiry uses settings.S3_LINK_EXPIRATION_MINUTES (converted to seconds)
    """

    key = f"uploads/{uuid.uuid4()}.pdf"
    print(key)
    expires_in = settings.S3_LINK_EXPIRATION_SECONDS
    bucket_name = settings.S3_BUCKET_NAME
    region = settings.S3_BUCKET_REGION
    try:
        s3 = boto3.client("s3", region_name=region)
        presigned_url = s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": bucket_name, "Key": key, "ContentType": content_type},
            ExpiresIn=expires_in,
        )
    except (NoCredentialsError, PartialCredentialsError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AWS credentials not configured on the server",
        )
    except (BotoCoreError, ClientError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not generate presigned URL: {exc}",
        ) from exc
    return S3PresignedInfo(
        bucket=bucket_name,
        region=region,
        key=key,
        url=presigned_url,
        expires_in=expires_in,
        method="PUT",
    )
