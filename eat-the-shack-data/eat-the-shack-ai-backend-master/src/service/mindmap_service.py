"""
PDF → 思维导图 Markdown 业务逻辑。
供 FastAPI api.py 调用，内部复用 app 的提取与 LLM 能力。
"""
from pathlib import Path

# 复用 app 中的实现
from ..app import (
    MARKDOWN_FOLDER,
    UPLOAD_FOLDER,
    ensure_nodes_full_links,
    extract_nodes_from_markdown,
    extract_text_from_pdf,
    extract_text_per_page,
    filter_personal_info_from_text,
    get_async_llm_client,
    markdown_add_links,
    save_markdown,
    save_nodes,
    text_to_mindmap_markdown,
)


async def generate_mindmap_from_pdf(
    path: Path,
    pdf_id: str,
    base_url: str = "",
) -> dict:
    """
    根据已保存的 PDF 文件生成思维导图 Markdown 并落盘。
    path: PDF 文件路径（已存在）
    pdf_id: 本次任务 id，用于保存 md / nodes.json
    base_url: 用于生成 node 中的完整 link，可为空（则用相对路径）
    返回 {"markdown": str, "pdf_id": str, "nodes": list}
    """
    text = extract_text_from_pdf(path)
    text = filter_personal_info_from_text(text) or text
    per_page = extract_text_per_page(path)
    per_page = [(pn, filter_personal_info_from_text(t) or t) for pn, t in per_page]

    if not text or len(text) < 10:
        raise ValueError("未能从 PDF 中提取到有效文字")

    client = get_async_llm_client()
    markdown = await text_to_mindmap_markdown(client, text, per_page=per_page)
    if not markdown:
        markdown = "# 文档概要\n\n（模型未返回有效结构）"

    markdown = markdown_add_links(markdown, pdf_id, per_page, base_url=base_url)
    save_markdown(markdown, pdf_id)
    nodes = extract_nodes_from_markdown(markdown)
    ensure_nodes_full_links(nodes, pdf_id, base_url)
    save_nodes(nodes, pdf_id)

    return {"markdown": markdown, "pdf_id": pdf_id, "nodes": nodes}
