"""
FastAPI：仅提供接口，业务逻辑在 service 层。
(1) POST /mindmap：PDF 上传 → 思维导图 Markdown
(2) POST /analyze-mistake：错题 PNG + pdf_id → 分析结果 JSON，可选 callback_url 回传
"""
import uuid
from pathlib import Path

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from .app import UPLOAD_FOLDER
from .service import analyze_mistake_to_payload, generate_mindmap_from_pdf

app = FastAPI(title="PDF 思维导图与错题分析 API", version="1.0")


@app.get("/")
def root():
    return {"service": "PDF 思维导图与错题分析 API", "docs": "/docs"}


# ---------- 功能一：接受 PDF，返回思维导图 Markdown ----------


@app.post("/mindmap")
async def mindmap_from_pdf(file: UploadFile = File(..., description="PDF 文件")):
    """上传 PDF，经 service 层生成思维导图，返回 Markdown 及 pdf_id。"""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="请上传 PDF 文件")

    pdf_id = str(uuid.uuid4())
    path = UPLOAD_FOLDER / f"{pdf_id}.pdf"
    try:
        content = await file.read()
        path.write_bytes(content)
    except Exception as e:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"保存 PDF 失败：{e}") from e

    try:
        result = await generate_mindmap_from_pdf(path, pdf_id, base_url="")
    except ValueError as e:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"生成思维导图失败：{e}") from e

    return {"markdown": result["markdown"], "pdf_id": result["pdf_id"]}


# ---------- 功能二：接受错题 PNG，返回 JSON 并可选回传 callback_url ----------


@app.post("/analyze-mistake")
async def analyze_mistake_api(
    image_question: UploadFile = File(..., description="题目图片（PNG/JPEG 等）"),
    image_solution: UploadFile = File(..., description="错误解题步骤图片"),
    pdf_id: str = Form(..., description="已生成思维导图对应的 pdf_id"),
    callback_url: str | None = Form(None, description="可选：将结果 JSON 原路 POST 回传到此 URL"),
):
    """上传题目图 + 解题步骤图及 pdf_id，返回错题分析 JSON；可选 callback_url 回传。"""
    allowed_suffixes = (".png", ".jpg", ".jpeg", ".webp", ".gif")
    for name, f in [("题目", image_question), ("解题步骤", image_solution)]:
        fn = (f.filename or "").lower()
        if not any(fn.endswith(s) for s in allowed_suffixes):
            raise HTTPException(status_code=400, detail=f"{name}请上传图片（png/jpg/webp/gif）")

    try:
        raw_q = await image_question.read()
        raw_s = await image_solution.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"读取图片失败：{e}") from e

    mime_q = image_question.content_type or "image/png"
    mime_s = image_solution.content_type or "image/png"
    if mime_q == "application/octet-stream":
        mime_q = "image/png"
    if mime_s == "application/octet-stream":
        mime_s = "image/png"

    try:
        payload = await analyze_mistake_to_payload(
            raw_q, raw_s, mime_q, mime_s, pdf_id.strip()
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"错题分析失败：{e}") from e

    if callback_url and callback_url.strip():
        try:
            async with httpx.AsyncClient(timeout=30.0) as client_http:
                r = await client_http.post(
                    callback_url.strip(),
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                r.raise_for_status()
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=502,
                detail=f"分析成功，但回传至 callback_url 失败：{e}",
            ) from e

    return payload
