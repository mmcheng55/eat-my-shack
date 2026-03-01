"""
Schemas for AWS S3 bucket discovery
"""

from pydantic import BaseModel


class S3BucketInfo(BaseModel):
    name: str
    region: str
    url: str


class S3PresignedInfo(BaseModel):
    bucket: str
    region: str
    key: str
    url: str
    expires_in: int
    method: str = "PUT"
