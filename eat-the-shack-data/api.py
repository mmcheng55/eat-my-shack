"""API server with graphDB, pdf-analysis, and wrong-questions routers."""

import asyncio
import hashlib
import json
import logging
import os
import re
from uuid import UUID
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from extractor import MarkdownExtractor
from graph_manager import GraphManager
from mistake_service import analyze_mistake_with_user_concepts
from pdf_service import (
    UPLOAD_FOLDER,
    extract_nodes_from_markdown,
    generate_mindmap_from_pdf,
    save_markdown,
    save_nodes,
)
from s3_service import S3Storage
from supabase_service import DatabaseMarkdownService, DatabaseWrongQuestionService

app = FastAPI(title="Knowledge Graph API", version="3.0")


def _validate_uuid(value: str, field_name: str = "UUID") -> str:
    """Validate that a string is a valid UUID format."""
    try:
        UUID(value)
        return value
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {field_name} format. Expected UUID string.",
        )


# Neo4j Aura configuration (use neo4j+s:// for encrypted connection)
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER") or os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
FEATHERLESS_API_KEY = os.getenv("FEATHERLESS_API_KEY")

if not NEO4J_URI:
    raise ValueError(
        "NEO4J_URI environment variable is required. Example: neo4j+s://your-instance.databases.neo4j.io"
    )
if not NEO4J_PASSWORD:
    raise ValueError("NEO4J_PASSWORD environment variable is required")


def _get_graph_manager() -> GraphManager:
    return GraphManager(
        NEO4J_URI,
        NEO4J_USER,
        NEO4J_PASSWORD,
        use_llm_merge=bool(FEATHERLESS_API_KEY),
        featherless_api_key=FEATHERLESS_API_KEY,
    )


def _make_graph_key(user_id: str, course_id: str) -> str:
    """Create composite key for user's course graph."""
    return f"{user_id}:course:{course_id}"


def _extract_s3_key(url: str) -> str:
    """Extract S3 key from various URL formats."""
    url = url.strip()
    if url.startswith("s3://"):
        # Format: s3://bucket/path/to/file
        parts = url[5:].split("/", 1)
        if len(parts) == 2:
            return parts[1]
    elif "s3" in url and url.startswith("https://"):
        # Format: https://bucket.s3.region.amazonaws.com/path/to/file
        path_start = url.find(".com/")
        if path_start > 0:
            return url[path_start + 5 :]
    # Assume it's already just the key
    return url


def _get_mime_type(filename: str) -> str:
    """Determine MIME type from file extension."""
    lower = filename.lower()
    if lower.endswith(".jpg") or lower.endswith(".jpeg"):
        return "image/jpeg"
    elif lower.endswith(".png"):
        return "image/png"
    elif lower.endswith(".gif"):
        return "image/gif"
    elif lower.endswith(".webp"):
        return "image/webp"
    else:
        return "image/png"  # Default fallback


def _has_user_graph(graph: GraphManager, user_id: str, course_id: str) -> bool:
    graph_key = _make_graph_key(user_id, course_id)
    user_graph = graph.get_user_graph(graph_key)
    return len(user_graph.get("concepts", [])) > 0


def _extract_node_names_from_upload(raw: bytes, filename: str) -> List[str]:
    if not raw:
        return []

    name = (filename or "").lower()
    text = raw.decode("utf-8", errors="ignore")

    if name.endswith(".json"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}") from e

        names: List[str] = []
        if isinstance(data, list):
            for item in data:
                if isinstance(item, str):
                    names.append(item.strip())
                elif isinstance(item, dict):
                    candidate = (
                        item.get("node")
                        or item.get("name")
                        or item.get("description")
                        or ""
                    )
                    if candidate.strip():
                        names.append(candidate.strip())
        return [n for n in names if n]

    lines = [ln.strip("- •\t ") for ln in text.splitlines()]
    return [ln for ln in lines if ln]


def _rewrite_markdown_links_for_s3(markdown: str, pdf_hash: str, s3_key: str) -> str:
    pattern = re.compile(
        rf"\((?:https?://[^)]+)?/view-pdf/{re.escape(pdf_hash)}\?page=(\d+)\)"
    )
    return pattern.sub(lambda m: f"({s3_key}?page={m.group(1)})", markdown)


def _score_similarity(text_a: str, text_b: str) -> float:
    a = (text_a or "").strip().lower()
    b = (text_b or "").strip().lower()
    if not a or not b:
        return 0.0
    if a in b or b in a:
        return 0.96
    return SequenceMatcher(None, a, b).ratio()


class WrongQuestionSimilarityMatch(BaseModel):
    concept_name: str
    score: float


class WrongQuestionSimilarity(BaseModel):
    node_index: int
    wrong_node_description: str
    matches: List[WrongQuestionSimilarityMatch]


graph_router = APIRouter(prefix="/graphDB", tags=["graphDB"])
pdf_router = APIRouter(prefix="/pdf-analysis", tags=["pdf-analysis"])
wrong_router = APIRouter(prefix="/wrong-questions", tags=["wrong-questions"])


@graph_router.get("/debug/list-graphs")
async def list_all_graphs():
    """Debug endpoint to list all graph keys stored in Neo4j."""
    graph = _get_graph_manager()
    try:
        # Query Neo4j for all Lecture nodes
        with graph.driver.session() as session:
            result = session.run(
                """
                MATCH (l:Lecture)
                RETURN l.name as graph_key
                ORDER BY l.name
                """
            )
            graph_keys = [record["graph_key"] for record in result]
            logger.info(f"Found {len(graph_keys)} graphs in Neo4j: {graph_keys}")
            return {"total_graphs": len(graph_keys), "graph_keys": graph_keys}
    finally:
        graph.close()


@graph_router.get("/{user_id}/{course_id}")
async def get_graph_by_user(user_id: str, course_id: str):
    """Get user's knowledge graph for a specific course."""
    course_id = _validate_uuid(course_id, "course_id")

    graph_key = _make_graph_key(user_id, course_id)
    logger.info(f"Getting graph for user_id={user_id}, course_id={course_id}")
    logger.info(f"Graph key: {graph_key}")

    graph = _get_graph_manager()
    try:
        user_graph = graph.get_user_graph(graph_key)
        stats = graph.get_user_stats(graph_key)

        logger.info(
            f"Retrieved graph - concepts: {len(user_graph.get('concepts', []))}, relationships: {len(user_graph.get('relationships', []))}"
        )

        return {
            "user_id": user_id,
            "course_id": course_id,
            "graph_key": graph_key,  # Include for debugging
            "has_graph": len(user_graph.get("concepts", [])) > 0,
            "concepts": user_graph.get("concepts", []),
            "relationships": user_graph.get("relationships", []),
            "stats": stats,
        }
    finally:
        graph.close()


@graph_router.post("/merge-mindmap")
async def merge_mindmap_to_graph(
    user_id: int = Form(...),
    course_id: str = Form(..., description="Course UUID from courses table"),
    history_id: Optional[str] = Form(None, description="Specific history_id to use"),
    source_label: Optional[str] = Form(None),
):
    course_id = _validate_uuid(course_id, "course_id")
    if history_id:
        history_id = _validate_uuid(history_id, "history_id")

    # Fetch markdown from Supabase
    db_service = DatabaseMarkdownService()

    if history_id:
        # Fetch specific history entry
        markdown_record = await db_service.get_markdown_by_history_id(history_id)
    else:
        # Fetch latest markdown for user's course
        markdown_record = await db_service.get_latest_markdown_by_user_course(
            user_id, course_id
        )

    if not markdown_record:
        raise HTTPException(
            status_code=404,
            detail="Markdown not found in Supabase for the given user and course",
        )

    markdown = markdown_record.get("raw_markdown", "").strip()
    if not markdown:
        raise HTTPException(status_code=400, detail="Fetched markdown is empty")

    graph_key = _make_graph_key(str(user_id), course_id)
    logger.info(f"Merge request: user_id={user_id}, course_id={course_id}")
    logger.info(f"Using graph_key: {graph_key}")
    source = (
        source_label.strip()
        if source_label and source_label.strip()
        else f"supabase:{history_id or 'latest'}"
    )
    extractor = MarkdownExtractor(source_url=source)
    concepts, relationships = extractor.extract(markdown)

    graph = _get_graph_manager()
    try:
        graph.save_graph(concepts, relationships, graph_key, source)
        graph_data = graph.get_user_graph(graph_key)
        stats = graph.get_user_stats(graph_key)
        return {
            "user_id": user_id,
            "course_id": course_id,
            "history_id": markdown_record.get("history_id"),
            "source": source,
            "extracted": {
                "concept_count": len(concepts),
                "relationship_count": len(relationships),
            },
            "graph_metadata": {
                "total_concepts": len(graph_data.get("concepts", [])),
                "total_relationships": len(graph_data.get("relationships", [])),
                "stats": stats,
            },
        }
    finally:
        graph.close()


@graph_router.post("/label-wrong-nodes")
async def label_wrong_nodes(
    user_id: str = Form(...),
    course_id: int = Form(..., description="Course ID (incremental from 1)"),
    nodes_file: Optional[UploadFile] = File(
        None,
        description="JSON/TXT file with wrong nodes (prefer wrong-question output)",
    ),
    nodes_text: Optional[str] = Form(
        None, description="Fallback comma-separated nodes"
    ),
    max_depth: int = Form(3),
):
    if course_id < 1:
        raise HTTPException(status_code=400, detail="course_id must be >= 1")

    if nodes_file is None and not (nodes_text and nodes_text.strip()):
        raise HTTPException(
            status_code=400,
            detail="Provide nodes_file or nodes_text",
        )

    graph_key = _make_graph_key(user_id, course_id)
    graph = _get_graph_manager()
    try:
        if not _has_user_graph(graph, user_id, course_id):
            raise HTTPException(
                status_code=404, detail="User graph does not exist for this course"
            )

        node_names: List[str] = []
        if nodes_file is not None:
            raw = await nodes_file.read()
            node_names.extend(
                _extract_node_names_from_upload(raw, nodes_file.filename or "")
            )
        if nodes_text and nodes_text.strip():
            node_names.extend([n.strip() for n in nodes_text.split(",") if n.strip()])

        node_names = list(dict.fromkeys(node_names))
        if not node_names:
            raise HTTPException(status_code=400, detail="No valid node names found")

        clusters = []
        nearby = set()
        for node_name in node_names:
            cluster = graph.find_connected_wrong_nodes(graph_key, node_name, max_depth)
            clusters.append(cluster)
            nearby.update(cluster.get("connected_wrong_nodes", []))
            nearby.update(
                item.get("name", "")
                for item in cluster.get("suggested_review_path", [])
            )

        nearby.discard("")
        return {
            "user_id": user_id,
            "course_id": course_id,
            "input_node_count": len(node_names),
            "updated_clusters": len(clusters),
            "nearby_wrong_nodes": sorted(list(nearby)),
            "clusters": clusters,
        }
    finally:
        graph.close()


@graph_router.get("/markdown/{user_id}/{course_id}")
async def get_markdown_history(
    user_id: int,
    course_id: str,
    history_id: Optional[str] = None,
):
    """Fetch markdown from Supabase markdown_history table."""
    course_id = _validate_uuid(course_id, "course_id")
    if history_id:
        history_id = _validate_uuid(history_id, "history_id")

    db_service = DatabaseMarkdownService()

    if history_id:
        markdown_record = await db_service.get_markdown_by_history_id(history_id)
        if not markdown_record:
            raise HTTPException(status_code=404, detail="Markdown history not found")
        return markdown_record
    else:
        markdown_records = await db_service.get_all_markdown_by_user_course(
            user_id, course_id
        )
        return {
            "user_id": user_id,
            "course_id": course_id,
            "total_count": len(markdown_records),
            "history": markdown_records,
        }


@pdf_router.post("/mindmap/")
async def pdf_to_mindmap(
    pdf_url: str = Form(..., description="S3 URL to PDF file"),
    user_id: int = Form(..., description="User ID from users table"),
    course_id: str = Form(..., description="Course UUID from courses table"),
):
    logger.info(
        f"[PDF_TO_MINDMAP] Starting request - user_id={user_id}, course_id={course_id}, pdf_url={pdf_url[:100]}"
    )
    course_id = _validate_uuid(course_id, "course_id")

    pdf_url = pdf_url.strip()
    if not pdf_url:
        raise HTTPException(status_code=400, detail="pdf_url cannot be empty")

    # Extract S3 key from URL (expected format: s3://bucket/key or https://bucket.s3.region.amazonaws.com/key)
    s3_key = None
    if pdf_url.startswith("s3://"):
        # Format: s3://bucket/path/to/file.pdf
        parts = pdf_url[5:].split("/", 1)
        if len(parts) == 2:
            s3_key = parts[1]
    elif "s3" in pdf_url and pdf_url.startswith("https://"):
        # Format: https://bucket.s3.region.amazonaws.com/path/to/file.pdf
        path_start = pdf_url.find(".com/")
        if path_start > 0:
            s3_key = pdf_url[path_start + 5 :]
    else:
        # Assume it's already just the key (e.g., "pdfs/abc123.pdf")
        s3_key = pdf_url

    if not s3_key or not s3_key.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF URL. Must be S3 URL or key pointing to a .pdf file",
        )

    logger.info(f"[PDF_TO_MINDMAP] Extracted S3 key: {s3_key}")
    storage = S3Storage.from_env()
    try:
        logger.info(f"[PDF_TO_MINDMAP] Starting S3 download from key: {s3_key}")
        content = storage.download_bytes(s3_key)
        logger.info(
            f"[PDF_TO_MINDMAP] S3 download completed - size: {len(content)} bytes"
        )
    except Exception as e:
        raise HTTPException(
            status_code=404, detail=f"Failed to download PDF from S3: {str(e)}"
        ) from e

    if not content:
        raise HTTPException(status_code=400, detail="Downloaded PDF is empty")

    pdf_hash = hashlib.sha256(content).hexdigest()
    logger.info(f"[PDF_TO_MINDMAP] PDF hash: {pdf_hash}")
    pdf_path = UPLOAD_FOLDER / f"{pdf_hash}.pdf"
    logger.info(f"[PDF_TO_MINDMAP] Writing PDF to disk: {pdf_path}")
    pdf_path.write_bytes(content)
    logger.info(f"[PDF_TO_MINDMAP] PDF written to disk successfully")

    try:
        logger.info(
            f"[PDF_TO_MINDMAP] Starting mindmap generation from PDF: {pdf_hash}"
        )
        result = await generate_mindmap_from_pdf(pdf_path, pdf_hash, base_url="")
        logger.info(f"[PDF_TO_MINDMAP] Mindmap generation completed successfully")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"[PDF_TO_MINDMAP] Mindmap generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"Mindmap generation failed: {e}"
        ) from e

    logger.info(f"[PDF_TO_MINDMAP] Rewriting markdown links for S3")
    markdown = _rewrite_markdown_links_for_s3(result["markdown"], pdf_hash, s3_key)
    logger.info(f"[PDF_TO_MINDMAP] Saving markdown to disk")
    save_markdown(markdown, pdf_hash)
    logger.info(f"[PDF_TO_MINDMAP] Extracting nodes from markdown")
    nodes = extract_nodes_from_markdown(markdown)
    logger.info(f"[PDF_TO_MINDMAP] Saving {len(nodes)} nodes to disk")
    save_nodes(nodes, pdf_hash)

    # Save to Supabase markdown_history (required)
    logger.info(
        f"[PDF_TO_MINDMAP] Saving to Supabase - user_id={user_id}, course_id={course_id}"
    )
    db_service = DatabaseMarkdownService()
    history_record = await db_service.insert_markdown(user_id, course_id, markdown)
    history_id = history_record.get("history_id") if history_record else None
    logger.info(f"[PDF_TO_MINDMAP] Saved to Supabase with history_id={history_id}")

    logger.info(
        f"[PDF_TO_MINDMAP] Request completed successfully - node_count={len(nodes)}, history_id={history_id}"
    )
    return {
        "pdf_hash": pdf_hash,
        "s3_bucket": storage.bucket,
        "s3_key": s3_key,
        "user_id": user_id,
        "course_id": course_id,
        "history_id": history_id,
        "node_count": len(nodes),
    }


@wrong_router.get("/history/{history_id}")
async def get_wrong_question_analysis(history_id: str):
    """Retrieve a specific wrong question analysis by history_id."""
    history_id = _validate_uuid(history_id, "history_id")

    db_service = DatabaseWrongQuestionService()
    record = await db_service.get_analysis_by_history_id(history_id)

    if not record:
        raise HTTPException(
            status_code=404, detail=f"Analysis with history_id {history_id} not found"
        )

    return record


@wrong_router.get("/history/{user_id}/{course_id}")
async def get_user_wrong_question_history(
    user_id: int,
    course_id: str,
):
    """Get all wrong question analyses for a user's course."""
    course_id = _validate_uuid(course_id, "course_id")

    db_service = DatabaseWrongQuestionService()
    records = await db_service.get_all_by_user_course(user_id, course_id)

    return {
        "user_id": user_id,
        "course_id": course_id,
        "count": len(records),
        "analyses": records,
    }


@wrong_router.post("")
async def wrong_questions(
    user_id: str = Form(...),
    course_id: str = Form(..., description="Course UUID from courses table"),
    image_question_url: str = Form(..., description="S3 URL to question image"),
    image_solution_url: str = Form(..., description="S3 URL to solution image"),
):
    course_id = _validate_uuid(course_id, "course_id")
    logger.info(f"Wrong questions request: user_id={user_id}, course_id={course_id}")

    graph_key = _make_graph_key(user_id, course_id)
    logger.info(f"Generated graph_key: {graph_key}")

    # Download images from S3
    storage = S3Storage.from_env()
    try:
        # Extract S3 keys from URLs
        question_key = _extract_s3_key(image_question_url)
        solution_key = _extract_s3_key(image_solution_url)

        logger.info(
            f"Downloading images from S3: question={question_key}, solution={solution_key}"
        )
        q_bytes = storage.download_bytes(question_key)
        s_bytes = storage.download_bytes(solution_key)

        logger.info(
            f"Downloaded image sizes: question={len(q_bytes) if q_bytes else 0} bytes, solution={len(s_bytes) if s_bytes else 0} bytes"
        )

        if not q_bytes or not s_bytes:
            logger.error(
                f"Failed to download images - question: {len(q_bytes) if q_bytes else 0} bytes, solution: {len(s_bytes) if s_bytes else 0} bytes"
            )
            raise HTTPException(
                status_code=400, detail="Failed to download images from S3"
            )

        # Determine MIME types from file extensions
        question_mime = _get_mime_type(question_key)
        solution_mime = _get_mime_type(solution_key)
        logger.info(
            f"Image MIME types: question={question_mime}, solution={solution_mime}"
        )

    except Exception as e:
        raise HTTPException(
            status_code=404, detail=f"Failed to download images from S3: {str(e)}"
        ) from e

    graph = _get_graph_manager()
    try:
        # Get user's concepts from their graph
        user_graph = graph.get_user_graph(graph_key)
        user_concepts = user_graph.get("concepts", [])
        logger.info(
            f"Found {len(user_concepts)} concepts in graph for key: {graph_key}"
        )

        # Allow empty graphs - will proceed with empty concept list

        # Analyze mistake with AI comparing to user's concepts
        result = await analyze_mistake_with_user_concepts(
            q_bytes,
            s_bytes,
            question_mime,
            solution_mime,
            user_concepts,
        )

        # Store analysis result in database
        db_service = DatabaseWrongQuestionService()
        db_record = await db_service.insert_analysis(
            user_id=int(user_id),
            course_id=course_id,
            analysis_data=result,
            question_url=image_question_url,
            solution_url=image_solution_url,
        )

        if not db_record:
            logger.error("Failed to save analysis to database")
        else:
            logger.info(
                f"Saved analysis with history_id: {db_record.get('history_id')}"
            )

        return {
            "history_id": str(db_record.get("history_id")) if db_record else None,
            "user_id": user_id,
            "course_id": course_id,
            "explanation": result.get("explanation", ""),
            "latex": result.get("latex", []),
            "related_concepts": result.get("related_concepts", []),
            "key_points": result.get("key_points", []),
            "question_url": image_question_url,
            "solution_url": image_solution_url,
        }
    finally:
        graph.close()


@app.get("/")
async def root():
    return {
        "service": "Knowledge Graph API",
        "docs": "/docs",
        "routers": ["graphDB", "pdf-analysis", "wrong-questions"],
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "neo4j_uri": NEO4J_URI}


app.include_router(graph_router)
app.include_router(pdf_router)
app.include_router(wrong_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8088)
