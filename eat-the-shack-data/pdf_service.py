"""
PDF processing service: Extract text, generate mindmaps, handle file operations.
Converted from eat-the-shack-ai-backend Flask implementation to FastAPI.
"""

import asyncio
import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI, OpenAI
from pypdf import PdfReader

# Directories for uploads and outputs
UPLOAD_FOLDER = Path("uploads")
UPLOAD_FOLDER.mkdir(exist_ok=True)
MARKDOWN_FOLDER = Path("saved_markdown")
MARKDOWN_FOLDER.mkdir(exist_ok=True)


def save_markdown(markdown: str, pdf_id: str) -> Path:
    """Save markdown to saved_markdown/{pdf_id}.md."""
    path = MARKDOWN_FOLDER / f"{pdf_id}.md"
    path.write_text(markdown, encoding="utf-8")
    return path


def extract_nodes_from_markdown(markdown: str) -> list[dict]:
    """
    Parse nodes and descriptions from mindmap markdown.
    Returns list of {"node", "description", "level", "page", "link"}
    """
    lines = markdown.split("\n")
    nodes: list[dict] = []
    for i, line in enumerate(lines):
        m = re.match(r"^(#+)\s+(.+)$", line.strip())
        if not m:
            continue
        level = len(m.group(1))
        rest = m.group(2).strip()
        node_text = rest
        page = None
        link: Optional[str] = None
        bracket = re.match(r"\[([^\]]+)\]\(([^)]+)\)", rest)
        if bracket:
            node_text = bracket.group(1).strip()
            link = bracket.group(2).strip()
            page_m = re.search(r"page=(\d+)", link)
            if page_m:
                page = int(page_m.group(1))
        description = node_text
        for j in range(i + 1, min(i + 4, len(lines))):
            next_line = lines[j].strip()
            if not next_line:
                continue
            if re.match(r"^#+\s", next_line):
                break
            next_line = next_line[:300]
            description = next_line
            break
        nodes.append(
            {
                "node": node_text,
                "description": description,
                "level": level,
                "page": page,
                "link": link,
            }
        )
    return nodes


def ensure_nodes_full_links(nodes: list[dict], pdf_id: str, base_url: str) -> None:
    """Complete or override links for each node to full view-pdf links."""
    prefix = (base_url or "http://127.0.0.1:8080").rstrip("/")
    path_base = f"/view-pdf/{pdf_id}"
    for n in nodes:
        page = n.get("page")
        if page is not None:
            n["link"] = f"{prefix}{path_base}?page={page}"
        else:
            if not n.get("link") or n["link"].startswith("/"):
                n["link"] = f"{prefix}{path_base}?page=1"
            elif n["link"].startswith("/"):
                n["link"] = prefix + n["link"]


def save_nodes(nodes: list[dict], pdf_id: str) -> Path:
    """Save node list to saved_markdown/{pdf_id}_nodes.json."""
    path = MARKDOWN_FOLDER / f"{pdf_id}_nodes.json"
    path.write_text(json.dumps(nodes, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_nodes(pdf_id: str) -> Optional[list[dict]]:
    """Load nodes from saved_markdown/{pdf_id}_nodes.json, return None if not found."""
    path = MARKDOWN_FOLDER / f"{pdf_id}_nodes.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def match_knowledge_to_nodes(mentioned: list[str], nodes: list[dict]) -> list[dict]:
    """Match knowledge point names from AI to nodes with their descriptions."""
    mentioned = [s.strip() for s in mentioned if s.strip()]
    if not mentioned or not nodes:
        return []
    result = []
    seen_nodes = set()
    for kw in mentioned:
        kw_lower = kw.lower()
        for n in nodes:
            node_name = (n.get("node") or "").strip()
            if node_name in seen_nodes:
                continue
            if (
                kw in node_name
                or node_name in kw
                or kw_lower in node_name.lower()
                or node_name.lower() in kw_lower
            ):
                result.append(
                    {
                        "node": node_name,
                        "description": n.get("description") or node_name,
                        "page": n.get("page"),
                        "link": n.get("link"),
                    }
                )
                seen_nodes.add(node_name)
    return result


def _llm_config():
    """Get LLM configuration from environment."""
    base_url = os.getenv("LLM_BASE_URL", "https://api.featherless.ai/v1")
    api_key = os.getenv(
        "LLM_API_KEY",
        "rc_25ce104409a3d145eeeaa5e00544af062bd1087fea578e087496ae07a236af9f",
    )
    timeout = float(os.getenv("LLM_TIMEOUT", "120"))
    return base_url, api_key, timeout


def get_llm_client():
    """Synchronous LLM client."""
    base_url, api_key, timeout = _llm_config()
    return OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)


def get_async_llm_client() -> AsyncOpenAI:
    """Asynchronous LLM client."""
    base_url, api_key, timeout = _llm_config()
    return AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=timeout)


def extract_text_from_pdf(filepath: Path) -> str:
    """Extract plain text from PDF, limited to avoid API limits."""
    import logging

    logger = logging.getLogger(__name__)
    logger.info(f"[EXTRACT_TEXT] Starting PDF text extraction from: {filepath}")
    reader = PdfReader(str(filepath))
    logger.info(f"[EXTRACT_TEXT] PDF has {len(reader.pages)} pages")
    parts = []
    total_chars = 0
    max_chars = 12000
    for page_num, page in enumerate(reader.pages, 1):
        if total_chars >= max_chars:
            logger.info(f"[EXTRACT_TEXT] Reached max_chars limit at page {page_num}")
            break
        text = page.extract_text() or ""
        take = min(len(text), max_chars - total_chars)
        if take > 0:
            parts.append(text[:take])
            total_chars += take
        if page_num % 10 == 0:
            logger.info(
                f"[EXTRACT_TEXT] Processed {page_num} pages, extracted {total_chars} chars"
            )
    result = (
        "\n\n".join(parts).strip()
        or "（未能从 PDF 中提取到文字，请确认文件为可选中文本的 PDF。）"
    )
    logger.info(
        f"[EXTRACT_TEXT] Text extraction completed - total {total_chars} chars from {len(parts)} pages"
    )
    return result


def filter_personal_info_from_text(text: str) -> str:
    """Remove lines containing personal information from PDF text."""
    if not text or not text.strip():
        return text
    keywords = (
        "姓名",
        "身份证",
        "身份证号",
        "电话",
        "手机",
        "住址",
        "地址",
        "邮箱",
        "电子邮箱",
        "联系方式",
        "出生日期",
        "籍贯",
        "民族",
        "学历",
        "工作单位",
        "个人简介",
        "个人信息",
    )
    pattern = re.compile(
        r"^[^\n]*?(?:"
        + "|".join(re.escape(k) for k in keywords)
        + r")[\s:：]\s*[^\n]+$",
        re.MULTILINE | re.IGNORECASE,
    )
    filtered = pattern.sub("", text)
    filtered = re.sub(r"\n{3,}", "\n\n", filtered).strip()
    return filtered or text


def extract_text_per_page(filepath: Path) -> list[tuple[int, str]]:
    """Extract text per page, return [(page_number_1based, page_text), ...]."""
    reader = PdfReader(str(filepath))
    result = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        result.append((i, text))
    return result


def build_text_with_page_markers(
    per_page: list[tuple[int, str]], max_chars: int = 10000
) -> str:
    """Concatenate per-page text with [第n页] markers for the model."""
    parts = []
    total = 0
    for page_num, text in per_page:
        if total >= max_chars:
            break
        block = f"[第{page_num}页]\n\n{text[: max_chars - total - 20]}"
        parts.append(block)
        total += len(block)
    return "\n\n".join(parts)


def parse_page_from_heading(title: str) -> tuple[str, Optional[int]]:
    """Parse page number annotation from heading, return (title_without_annotation, page_number or None)."""
    title = title.strip()
    m = re.search(r"[(（]\s*第\s*(\d+)\s*页\s*[)）]\s*$", title)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    m = re.search(r"\[\s*第\s*(\d+)\s*页\s*\]\s*$", title)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    m = re.search(r"\s+第\s*(\d+)\s*页\s*$", title)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    m = re.search(r"\[\s*[pP]\s*(\d+)\s*\]\s*$", title, re.IGNORECASE)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    return title, None


def filter_personal_info_from_markdown(markdown: str) -> str:
    """Remove personal information related headings and content from markdown."""
    if not markdown or not markdown.strip():
        return markdown
    lines = markdown.split("\n")
    out: list[str] = []
    skip_until_level: Optional[int] = None
    i = 0
    personal_title_start = re.compile(
        r"^(个人(?:信息|简介|资料|情况|总结)|姓名|身份证|电话|手机|住址|地址|邮箱|联系方式|出生日期|籍贯|民族|学历|工作单位)"
    )
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            if skip_until_level is None:
                out.append(line)
            i += 1
            continue
        m = re.match(r"^(#+)\s+(.+)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            title_clean = re.sub(r"\s*\(第\d+页\)\s*$", "", title).strip()
            if personal_title_start.search(title_clean):
                skip_until_level = level
                i += 1
                continue
            if skip_until_level is not None:
                if level <= skip_until_level:
                    skip_until_level = None
                else:
                    i += 1
                    continue
            out.append(line)
            i += 1
            continue
        if skip_until_level is not None:
            i += 1
            continue
        if re.match(r"^[-*]\s+", stripped) and re.search(
            r"\d{11}|\d{17}[\dXx]|\d{3,4}[-\s]?\d{7,8}", line
        ):
            i += 1
            continue
        out.append(line)
        i += 1
    result = "\n".join(out).strip()
    if not result or "#" not in result or len(result) < 50:
        return markdown
    return result


def find_page_for_heading(heading_text: str, per_page: list[tuple[int, str]]) -> int:
    """Find most likely page number for heading text (fallback when model doesn't annotate)."""
    if not heading_text or not per_page:
        return 1
    clean = heading_text.strip()
    if not clean:
        return 1
    for page_num, text in per_page:
        if clean in text:
            return page_num
    search = clean[:50].strip() if len(clean) > 50 else clean
    for page_num, text in per_page:
        if search in text:
            return page_num
    words = [w for w in re.split(r"\s+", clean) if len(w) > 1]
    if words:
        best_page, best_count = 1, 0
        for page_num, text in per_page:
            count = sum(1 for w in words if w in text)
            if count > best_count:
                best_count = count
                best_page = page_num
        if best_count > 0:
            return best_page
    return 1


def markdown_add_links(
    markdown: str,
    pdf_id: str,
    per_page: list[tuple[int, str]],
    base_url: str = "",
) -> str:
    """Add PDF page jump links to each heading line."""
    lines = markdown.split("\n")
    out = []
    prefix = base_url.rstrip("/") if base_url else ""
    for line in lines:
        m = re.match(r"^(#+)\s+(.+)$", line)
        if m:
            level, title = m.group(1), m.group(2).strip()
            title_clean, page_from_model = parse_page_from_heading(title)
            if page_from_model is not None:
                page = page_from_model
                title = title_clean
            else:
                page = find_page_for_heading(title, per_page)
            path = f"/view-pdf/{pdf_id}?page={page}"
            url = f"{prefix}{path}" if prefix else path
            out.append(f"{level} [{title}]({url})")
        else:
            out.append(line)
    return "\n".join(out)


async def text_to_mindmap_markdown(
    client: AsyncOpenAI, text: str, per_page: Optional[list] = None
) -> str:
    """Async call to AI model to convert document to mindmap Markdown."""
    import logging

    logger = logging.getLogger(__name__)
    logger.info(
        f"[TEXT_TO_MINDMAP] Starting LLM call - text_length={len(text)}, has_per_page={per_page is not None}"
    )
    if per_page:
        text_with_pages = build_text_with_page_markers(per_page, max_chars=10000)
        logger.info(
            f"[TEXT_TO_MINDMAP] Built text with page markers - length={len(text_with_pages)}"
        )
        prompt = """你是一个文档分析助手。下面文档中已用 [第n页] 标出每一页的内容范围。请提炼出清晰的结构化要点，整理成思维导图所需的 Markdown 格式。

要求：
1. 只输出 Markdown，不要任何开场白、解释或结尾说明。
2. 用 # 表示一级主题（文档标题/核心主题），## 表示二级分支，### 表示三级，以此类推。
3. 每个节点用简短短语，不要长段落。
4. 保留逻辑层次和重点，便于做成思维导图。
5. 重要：每个标题末尾必须标注该要点所在页码，格式为 (第n页)，例如：## 核心概念 (第2页)、### 定义 (第3页)。页码根据内容前的 [第n页] 标记判断，确保与文档一致。
6. 隐私过滤：不要包含与个人隐私相关的总结或节点。若文档中有姓名、身份证号、电话、手机、住址、邮箱、个人简介、联系方式、出生日期等具体个人信息，请在思维导图中完全省略该部分，或仅保留类别名（如「联系方式」）而不写出任何具体数值或姓名。

文档内容：
"""
        full_prompt = prompt + text_with_pages
    else:
        prompt = """你是一个文档分析助手。请根据下面提供的文档内容，提炼出清晰的结构化要点，整理成思维导图所需的 Markdown 格式。

要求：
1. 只输出 Markdown，不要任何开场白、解释或结尾说明。
2. 用 # 表示一级主题（文档标题/核心主题），## 表示二级分支，### 表示三级，以此类推。
3. 每个节点用简短短语，不要长段落。
4. 保留逻辑层次和重点，便于做成思维导图。
5. 隐私过滤：不要包含与个人隐私相关的总结或节点。若文档中有姓名、身份证号、电话、手机、住址、邮箱、个人简介、联系方式、出生日期等具体个人信息，请在思维导图中完全省略该部分，或仅保留类别名而不写出任何具体数值或姓名。

文档内容：
"""
        full_prompt = prompt + text[:10000]
    model = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
    logger.info(f"[TEXT_TO_MINDMAP] Calling LLM API - model={model}, max_tokens=4096")
    completion = await client.chat.completions.create(
        model=model,
        max_tokens=4096,
        messages=[
            {
                "role": "system",
                "content": "你只输出符合要求的 Markdown 思维导图结构，不输出其他内容。必须使用 #、##、### 等层级标题形式，不要输出纯段落或散文；第一行必须是一级标题 #。",
            },
            {"role": "user", "content": full_prompt},
        ],
        temperature=0.3,
    )
    logger.info(f"[TEXT_TO_MINDMAP] LLM API call completed")
    raw = (completion.choices[0].message.content or "").strip()
    logger.info(f"[TEXT_TO_MINDMAP] Received response - length={len(raw)}")
    if raw.startswith("```"):
        raw = re.sub(r"^```\w*\n?", "", raw)
        raw = re.sub(r"\n?```\s*$", "", raw)
    raw = raw.strip()
    logger.info(f"[TEXT_TO_MINDMAP] Filtering personal info from markdown")
    raw = filter_personal_info_from_markdown(raw)
    logger.info(
        f"[TEXT_TO_MINDMAP] Markdown generation completed - final length={len(raw)}"
    )
    return raw


async def generate_mindmap_from_pdf(
    path: Path,
    pdf_id: str,
    base_url: str = "",
) -> dict:
    """
    Generate mindmap Markdown from saved PDF file and save to disk.
    Returns {"markdown": str, "pdf_id": str, "nodes": list}
    """
    import logging

    logger = logging.getLogger(__name__)
    logger.info(
        f"[GENERATE_MINDMAP] Starting mindmap generation - pdf_id={pdf_id}, path={path}"
    )

    # Extract text from PDF
    logger.info(f"[GENERATE_MINDMAP] Step 1/8: Extracting text from PDF")
    text = extract_text_from_pdf(path)
    logger.info(f"[GENERATE_MINDMAP] Step 2/8: Filtering personal info from text")
    text = filter_personal_info_from_text(text) or text
    logger.info(f"[GENERATE_MINDMAP] Step 3/8: Extracting text per page")
    per_page = extract_text_per_page(path)
    logger.info(f"[GENERATE_MINDMAP] Extracted {len(per_page)} pages")
    per_page = [(pn, filter_personal_info_from_text(t) or t) for pn, t in per_page]

    if not text or len(text) < 10:
        logger.error(f"[GENERATE_MINDMAP] Failed: No valid text extracted from PDF")
        raise ValueError("未能从 PDF 中提取到有效文字")

    logger.info(f"[GENERATE_MINDMAP] Step 4/8: Creating LLM client and calling API")
    client = get_async_llm_client()
    markdown = await text_to_mindmap_markdown(client, text, per_page=per_page)
    if not markdown:
        logger.warning(f"[GENERATE_MINDMAP] LLM returned empty markdown, using default")
        markdown = "# 文档概要\n\n（模型未返回有效结构）"

    # Process markdown and save files
    logger.info(f"[GENERATE_MINDMAP] Step 5/8: Adding links to markdown")
    markdown = markdown_add_links(markdown, pdf_id, per_page, base_url)
    logger.info(f"[GENERATE_MINDMAP] Step 6/8: Saving markdown to disk")
    save_markdown(markdown, pdf_id)
    logger.info(f"[GENERATE_MINDMAP] Step 7/8: Extracting nodes from markdown")
    nodes = extract_nodes_from_markdown(markdown)
    logger.info(f"[GENERATE_MINDMAP] Found {len(nodes)} nodes")
    ensure_nodes_full_links(nodes, pdf_id, base_url)
    logger.info(f"[GENERATE_MINDMAP] Step 8/8: Saving nodes to disk")
    save_nodes(nodes, pdf_id)
    logger.info(
        f"[GENERATE_MINDMAP] Mindmap generation completed successfully - {len(nodes)} nodes created"
    )

    return {"markdown": markdown, "pdf_id": pdf_id, "nodes": nodes}
