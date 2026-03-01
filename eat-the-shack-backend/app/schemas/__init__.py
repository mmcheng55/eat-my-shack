"""
Schemas Package
Pydantic models for request/response validation
"""

from app.schemas.analysis import ProblematicNodesResponse, QuizQuestion, QuizRequest, QuizResponse, ScopeNodesResponse
from app.schemas.aws import S3BucketInfo, S3PresignedInfo
from app.schemas.course import CourseCreate, CourseMaterialReferenceCreate, CourseMaterialReferenceSchema, CourseSchema, CourseDetailSchema  # type: ignore F401
from app.schemas.user import UserCreate, UserLogin, UserInDB
