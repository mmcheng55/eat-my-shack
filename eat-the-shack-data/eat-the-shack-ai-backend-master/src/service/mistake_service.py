"""
错题分析业务逻辑：题目图 + 解题步骤图 + pdf_id → 分析结果 payload。
供 FastAPI api.py 调用。
"""
import re

from ..app import (
    _compress_image_for_api,
    analyze_mistake_with_ai,
    get_async_llm_client,
    load_nodes,
)


def _extract_latex_list(text: str) -> list[str]:
    """从讲解文本中提取所有 $...$ 与 $$...$$ 内的 LaTeX，返回列表。"""
    out = []
    for m in re.finditer(r"\$\$([\s\S]*?)\$\$|\$([^$]+)\$", text):
        out.append((m.group(1) or m.group(2) or "").strip())
    return out


async def analyze_mistake_to_payload(
    image_question_bytes: bytes,
    image_solution_bytes: bytes,
    mime_question: str,
    mime_solution: str,
    pdf_id: str,
) -> dict:
    """
    根据题目图、解题步骤图及 pdf_id 生成错题分析 JSON payload。
    返回格式与 api.py 原 /analyze-mistake 一致：
    {"content": {"markdown": str, "latex": list}, "similar_node": list}
    """
    nodes = load_nodes(pdf_id)
    if not nodes:
        raise ValueError("未找到该 pdf_id 对应的知识点列表，请先调用 /mindmap 上传 PDF 并生成思维导图")

    if len(image_question_bytes) > 8 * 1024 * 1024 or len(image_solution_bytes) > 8 * 1024 * 1024:
        raise ValueError("单张图片大小不能超过 8MB")

    b64_q, mime_q = _compress_image_for_api(image_question_bytes, mime_question)
    b64_s, mime_s = _compress_image_for_api(image_solution_bytes, mime_solution)
    client = get_async_llm_client()
    out = await analyze_mistake_with_ai(client, b64_q, mime_q, b64_s, mime_s, nodes)

    explanation = out.get("explanation", "")
    matched = out.get("matched_nodes", [])
    latex_list = _extract_latex_list(explanation)
    similar_node = [
        {"index": i + 1, "description": item.get("description") or item.get("node") or ""}
        for i, item in enumerate(matched)
    ]
    return {
        "content": {"markdown": explanation, "latex": latex_list},
        "similar_node": similar_node,
    }
