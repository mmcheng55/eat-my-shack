"""Course service: database operations for courses and their materials."""

from typing import Optional, Sequence
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.course import Course, CourseMaterialReference, MaterialType
from app.schemas.course import CourseCreate, CourseMaterialReferenceCreate


class CourseService:
    @staticmethod
    async def get_by_id(db: AsyncSession, course_id: UUID) -> Optional[Course]:
        result = await db.execute(select(Course).where(Course.course_id == course_id))
        return result.scalars().first()

    @staticmethod
    async def list_by_owner(db: AsyncSession, owner_id: int) -> list[Course]:
        result = await db.execute(select(Course).where(Course.owner_id == owner_id))
        return list(result.scalars().all())

    @staticmethod
    async def create(db: AsyncSession, course_in: CourseCreate, owner_id: int) -> Course:
        course = Course(
            course_title=course_in.course_title,
            mindmap_url="",
            owner_id=owner_id,
        )
        db.add(course)
        await db.commit()
        await db.refresh(course)
        return course

    @staticmethod
    async def add_reference(db: AsyncSession, reference_in: CourseMaterialReferenceCreate) -> CourseMaterialReference:
        reference = CourseMaterialReference(
            course_id=reference_in.course_id,
            user_id=reference_in.user_id,
            pdf_name=reference_in.pdf_name,
            pdf_url=reference_in.pdf_url,
            material_type=reference_in.material_type,
        )
        db.add(reference)
        await db.commit()
        await db.refresh(reference)
        return reference

    @staticmethod
    async def add_other_reference(
        db: AsyncSession,
        *,
        course_id: UUID,
        user_id: int,
        file_name: str,
        aws_bucket_url: str,
    ) -> CourseMaterialReference:
        reference = CourseMaterialReference(
            course_id=course_id,
            user_id=user_id,
            pdf_name=file_name,
            pdf_url=aws_bucket_url,
            material_type=MaterialType.OTHER,
        )
        db.add(reference)
        await db.commit()
        await db.refresh(reference)
        return reference

    @staticmethod
    async def list_references_by_course(db: AsyncSession, course_id: UUID) -> Sequence[CourseMaterialReference]:
        result = await db.execute(
            select(CourseMaterialReference).where(CourseMaterialReference.course_id == course_id)
        )
        return result.scalars().all()

    @staticmethod
    async def list_references_by_owner(db: AsyncSession, owner_id: int) -> list[CourseMaterialReference]:
        course_ids = [course.course_id for course in await CourseService.list_by_owner(db, owner_id)]
        if not course_ids:
            return []
        result = await db.execute(
            select(CourseMaterialReference).where(CourseMaterialReference.course_id.in_(course_ids))
        )
        return list(result.scalars().all())
