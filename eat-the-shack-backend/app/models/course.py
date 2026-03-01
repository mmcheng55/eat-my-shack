import enum
import uuid
from sqlalchemy import Column, String, TIMESTAMP, ForeignKey, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.db.base import Base


class Course(Base):
	__tablename__ = "courses"

	course_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
	course_title = Column(String, nullable=True)
	created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
	mindmap_url = Column(String, nullable=True)
	owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)


class MaterialType(enum.Enum):
	ASSIGNMENT = "assignment"
	LECTURE = "lecture"
	OTHER = "other"


class CourseMaterialReference(Base):
	__tablename__ = "course_material_references"

	material_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
	course_id = Column(UUID(as_uuid=True), ForeignKey("courses.course_id"), nullable=False)
	user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Matches type of User.id
	pdf_name = Column(String, nullable=False)
	pdf_url = Column(String, nullable=True)
	material_type = Column(Enum(MaterialType), nullable=True)