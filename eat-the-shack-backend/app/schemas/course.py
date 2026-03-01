from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from app.models.course import MaterialType

# Course Schemas
class CourseBase(BaseModel):
    course_title: Optional[str] = None
    mindmap_url: Optional[str] = None
    owner_id: Optional[int] = None


class CourseCreate(BaseModel):
    course_title: Optional[str] = None


class CourseSchema(CourseBase):
    course_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


# Course Material Reference Schemas
class CourseMaterialReferenceBase(BaseModel):
    course_id: UUID
    user_id: int
    pdf_name: str
    pdf_url: Optional[str] = None
    material_type: Optional[MaterialType] = None


class CourseMaterialReferenceCreate(CourseMaterialReferenceBase):
    pass


class CourseMaterialReferenceSchema(CourseMaterialReferenceBase):
    material_id: UUID
    
    class Config:
        from_attributes = True


class CourseDetailSchema(CourseSchema):
    materials: List[CourseMaterialReferenceSchema] = []
