from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.api import deps
from app.models.course import MaterialType
from app.schemas.analysis import ProblematicNodesResponse, QuizRequest, QuizResponse, ScopeNodesResponse
from app.schemas.course import (
    CourseSchema,
    CourseCreate,
    CourseMaterialReferenceSchema,
    CourseMaterialReferenceCreate,
    CourseDetailSchema,
)
from app.services.analysis_service import AnalysisService
from app.services.course_service import CourseService

router = APIRouter()


@router.post("/course", response_model=CourseSchema)
async def create_course(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_in: CourseCreate,
):
    course = await CourseService.create(db, course_in, owner_id=current_user.id)
    return course


@router.post("/submit-reference", response_model=CourseMaterialReferenceSchema)
async def submit_reference(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    reference_in: CourseMaterialReferenceCreate,
):
    course = await CourseService.get_by_id(db, reference_in.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    reference = await CourseService.add_reference(db, reference_in)
    return reference


@router.post("/upload-other-reference", response_model=CourseMaterialReferenceSchema)
async def upload_other_reference(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_id: UUID,
    user_id: int,
    file_name: str,
    aws_bucket_url: str,
):
    course = await CourseService.get_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    reference = await CourseService.add_other_reference(
        db,
        course_id=course_id,
        user_id=user_id,
        file_name=file_name,
        aws_bucket_url=aws_bucket_url,
    )
    return reference


@router.get("/course/{course_id}", response_model=CourseDetailSchema)
async def get_course_with_files(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_id: UUID,
):
    course = await CourseService.get_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    references = await CourseService.list_references_by_course(db, course_id)
    return CourseDetailSchema(
        course_id=course.course_id,
        course_title=course.course_title,
        mindmap_url=course.mindmap_url,
        created_at=course.created_at,
        materials=list(references),
    )


@router.get("/courses", response_model=list[CourseSchema])
async def list_user_courses(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
):
    courses = await CourseService.list_by_owner(db, current_user.id)
    return courses


@router.get("/courses/{course_id}/references", response_model=list[CourseMaterialReferenceSchema])
async def list_course_references(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_id: UUID,
):
    course = await CourseService.get_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    references = await CourseService.list_references_by_course(db, course_id)
    return list(references)


@router.get("/courses/{course_id}/problematic-nodes", response_model=ProblematicNodesResponse)
async def get_problematic_nodes(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_id: UUID,
):
    course = await CourseService.get_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    record = await AnalysisService.fetch_latest_wrong_analysis(
        db, user_id=current_user.id, course_id=course_id
    )
    analysis_json = record.analysis_json if record else None
    return AnalysisService.map_problematic_nodes(analysis_json)


@router.get("/courses/{course_id}/scope-nodes", response_model=ScopeNodesResponse)
async def get_scope_nodes(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_id: UUID,
):
    course = await CourseService.get_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    record = await AnalysisService.fetch_latest_wrong_analysis(
        db, user_id=current_user.id, course_id=course_id
    )
    analysis_json = record.analysis_json if record else None
    return AnalysisService.map_scope_nodes(course_id, analysis_json)


@router.post("/courses/{course_id}/quiz", response_model=QuizResponse)
async def generate_quiz(
    *,
    db: AsyncSession = Depends(deps.get_db),
    current_user=Depends(deps.get_current_user),
    course_id: UUID,
    quiz_request: QuizRequest,
):
    course = await CourseService.get_by_id(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this course")

    # 1. Fetch incorrect nodes from the database for this course/user
    record = await AnalysisService.fetch_latest_wrong_analysis(
        db, user_id=current_user.id, course_id=course_id
    )
    incorrect_nodes: list[str] = []
    if record and record.analysis_json:
        incorrect_nodes = record.analysis_json.get("connected_wrong_nodes", []) or []

    return AnalysisService.build_quiz_via_featherless(course_id, quiz_request, incorrect_nodes=incorrect_nodes)
