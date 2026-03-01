"""
API v1 Package
"""

from fastapi import APIRouter
from app.api.v1.endpoints import users, courses, auth, aws

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(aws.router)
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(courses.router, tags=["courses"])
