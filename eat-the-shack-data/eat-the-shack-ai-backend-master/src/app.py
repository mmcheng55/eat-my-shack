import asyncio
import base64
import io
import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Optional

from flask import Flask, request, render_template, jsonify, send_file
from openai import AsyncOpenAI, OpenAI
from PIL import Image
from pypdf import PdfReader

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB
UPLOAD_FOLDER = Path(__file__).parent / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)
MARKDOWN_FOLDER = Path(__file__).parent / "saved_markdown"
MARKDOWN_FOLDER.mkdir(exist_ok=True)


def save_markdown(markdown: str, pdf_id: str) -> Path:
    """将 markdown 保存到本地 saved_markdown/{pdf_id}.md。"""
    path = MARKDOWN_FOLDER / f"{pdf_id}.md"
    path.write_text(markdown, encoding="utf-8")
    return path


def extract_nodes_from_markdown(markdown: str) -> list[dict]:
    """
    从思维导图 markdown 中解析出 node 与知识点描述的字典列表。
    每项为 {"node", "description", "level", "page", "link"}；
    link 与 mindmap 中该节点跳转 PDF 的链接一致（[标题](link) 中的 url）。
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
        nodes.append({
            "node": node_text,
            "description": description,
            "level": level,
            "page": page,
            "link": link,
        })
    return nodes


def ensure_nodes_full_links(nodes: list[dict], pdf_id: str, base_url: str) -> None:
    """
    为每个 node 补全或覆盖为完整 view-pdf 链接（与 mindmap 一致）。
    格式：{base_url}/view-pdf/{pdf_id}?page={page}，若无 base_url 则用 http://127.0.0.1:5000。
    """
    prefix = (base_url or "http://127.0.0.1:5000").rstrip("/")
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
    """将节点列表保存到本地 saved_markdown/{pdf_id}_nodes.json。"""
    path = MARKDOWN_FOLDER / f"{pdf_id}_nodes.json"
    path.write_text(json.dumps(nodes, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_nodes(pdf_id: str) -> Optional[list[dict]]:
    """从 saved_markdown/{pdf_id}_nodes.json 加载节点列表，不存在则返回 None。"""
    path = MARKDOWN_FOLDER / f"{pdf_id}_nodes.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def match_knowledge_to_nodes(mentioned: list[str], nodes: list[dict]) -> list[dict]:
    """根据 AI 返回的知识点名称列表，在 nodes 中匹配出对应的 node 及其 description。"""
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
            if kw in node_name or node_name in kw or kw_lower in node_name.lower() or node_name.lower() in kw_lower:
                result.append({
                    "node": node_name,
                    "description": n.get("description") or node_name,
                    "page": n.get("page"),
                    "link": n.get("link"),
                })
                seen_nodes.add(node_name)
    return result


# 客户端（featherless.ai，API Key 不变）
# 可通过环境变量 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 覆盖
def _llm_config():
    base_url = os.getenv("LLM_BASE_URL", "https://api.featherless.ai/v1")
    api_key = os.getenv(
        "LLM_API_KEY",
        "rc_25ce104409a3d145eeeaa5e00544af062bd1087fea578e087496ae07a236af9f",
    )
    timeout = float(os.getenv("LLM_TIMEOUT", "120"))
    return base_url, api_key, timeout


def get_llm_client():
    """同步客户端（兼容旧用法）。"""
    base_url, api_key, timeout = _llm_config()
    return OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)


def get_async_llm_client() -> AsyncOpenAI:
    """异步客户端，用于单线程异步编程。"""
    base_url, api_key, timeout = _llm_config()
    return AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=timeout)


def extract_text_from_pdf(filepath: Path) -> str:
    """从 PDF 提取纯文本，限制长度避免超出 API 限制。"""
    reader = PdfReader(str(filepath))
    parts = []
    total_chars = 0
    max_chars = 12000  # 预留空间给 prompt 和回复
    for page in reader.pages:
        if total_chars >= max_chars:
            break
        text = page.extract_text() or ""
        take = min(len(text), max_chars - total_chars)
        if take > 0:
            parts.append(text[:take])
            total_chars += take
    return "\n\n".join(parts).strip() or "（未能从 PDF 中提取到文字，请确认文件为可选中文本的 PDF。）"


def filter_personal_info_from_text(text: str) -> str:
    """
    从提取的 PDF 文本中删除明显属于个人信息的行（如「姓名：xxx」「电话：xxx」「身份证：xxx」等），
    减少传入 LLM 的隐私内容。
    """
    if not text or not text.strip():
        return text
    keywords = (
        "姓名", "身份证", "身份证号", "电话", "手机", "住址", "地址", "邮箱", "电子邮箱",
        "联系方式", "出生日期", "籍贯", "民族", "学历", "工作单位", "个人简介", "个人信息",
    )
    pattern = re.compile(
        r"^[^\n]*?(?:" + "|".join(re.escape(k) for k in keywords) + r")[\s:：]\s*[^\n]+$",
        re.MULTILINE | re.IGNORECASE,
    )
    filtered = pattern.sub("", text)
    # 删除因去行而产生的多余空行，保留段落结构
    filtered = re.sub(r"\n{3,}", "\n\n", filtered).strip()
    return filtered or text


def extract_text_per_page(filepath: Path) -> list[tuple[int, str]]:
    """按页提取文本，返回 [(页码1-based, 该页文本), ...]。"""
    reader = PdfReader(str(filepath))
    result = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        result.append((i, text))
    return result


def build_text_with_page_markers(per_page: list[tuple[int, str]], max_chars: int = 10000) -> str:
    """将按页文本拼接成带 [第n页] 标记的字符串，供模型标注页码。"""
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
    """从标题中解析页码标注，返回 (去掉标注后的标题, 页码或None)。支持 (第3页)、[第3页]、第3页、[p3] 等。"""
    title = title.strip()
    # (第n页) 或 （第 n 页）
    m = re.search(r"[(（]\s*第\s*(\d+)\s*页\s*[)）]\s*$", title)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    # [第n页]
    m = re.search(r"\[\s*第\s*(\d+)\s*页\s*\]\s*$", title)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    # 第n页 结尾（无括号）
    m = re.search(r"\s+第\s*(\d+)\s*页\s*$", title)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    # [pn] 或 [p n]
    m = re.search(r"\[\s*[pP]\s*(\d+)\s*\]\s*$", title, re.IGNORECASE)
    if m:
        return title[: m.start()].strip(), int(m.group(1))
    return title, None


# 个人信息过滤：从思维导图 markdown 中移除与个人隐私相关的节点/总结（保证不破坏 # 层级结构）
def filter_personal_info_from_markdown(markdown: str) -> str:
    """
    删除 markdown 中与个人信息相关的标题行及其下属内容（到下一同级或更高级标题为止），
    以及明显包含手机号/身份证号/电话格式的列表行。
    仅当标题**以**个人信息类关键词开头时才删除，避免误删「IP地址」「企业联系方式」等；
    若过滤后无任何 # 标题或内容过短，则返回原文以保持 mindmap 形式有效。
    """
    if not markdown or not markdown.strip():
        return markdown
    lines = markdown.split("\n")
    out: list[str] = []
    skip_until_level: Optional[int] = None
    i = 0
    # 仅匹配“以这些词开头”的标题，避免误删正常章节（如 IP地址、企业联系方式）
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
            # 去掉末尾 (第n页) 再判断，避免误判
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
    # 若过滤后没有 # 标题或内容过短，保留原文，确保 mindmap 能正常渲染
    if not result or "#" not in result or len(result) < 50:
        return markdown
    return result


def find_page_for_heading(heading_text: str, per_page: list[tuple[int, str]]) -> int:
    """根据标题文本在按页文本中查找最可能出现的页码（仅当模型未标注页码时使用）。"""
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
    # 按词匹配：标题中的词在哪一页出现最多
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
    """为每个标题行附加跳转到 PDF 对应页的链接。优先使用模型标注的 (第n页)，否则用 find_page_for_heading 匹配。"""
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
    """异步调用 AI 模型将文档内容整理为思维导图用的 Markdown。单线程异步，不阻塞事件循环。"""
    if per_page:
        text_with_pages = build_text_with_page_markers(per_page, max_chars=10000)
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
    completion = await client.chat.completions.create(
        model=model,
        max_tokens=4096,
        messages=[
            {"role": "system", "content": "你只输出符合要求的 Markdown 思维导图结构，不输出其他内容。必须使用 #、##、### 等层级标题形式，不要输出纯段落或散文；第一行必须是一级标题 #。"},
            {"role": "user", "content": full_prompt},
        ],
        temperature=0.3,
    )
    raw = (completion.choices[0].message.content or "").strip()
    # 去掉可能的 markdown 代码块包裹
    if raw.startswith("```"):
        raw = re.sub(r"^```\w*\n?", "", raw)
        raw = re.sub(r"\n?```\s*$", "", raw)
    raw = raw.strip()
    # 后处理：删除与个人信息相关的标题及其下属内容、含手机/身份证/电话的列表行
    raw = filter_personal_info_from_markdown(raw)
    return raw


async def analyze_mistake_with_ai(
    client: AsyncOpenAI,
    image_question_base64: str,
    image_question_mime: str,
    image_solution_base64: str,
    image_solution_mime: str,
    nodes: list[dict],
) -> dict:
    """
    将题目图 + 错误解题步骤图与知识点列表发给 AI，要求分析涉及的知识点并基于 node/description 进行讲解。
    返回 {"explanation": str, "knowledge_points": list[str], "matched_nodes": list[dict]}。
    """
    nodes_text = "\n".join(
        f"- node: {n.get('node', '')}, description: {n.get('description', '')}"
        for n in nodes[:80]
    )
    prompt = f"""你正在分析一道错题。我提供了两张图片：
- 第一张图：题目（原题）。
- 第二张图：用户自己的错误解题步骤。

下面是可以参考的知识点列表（来自一份教材/笔记的思维导图），每项包含 node（知识点名称）和 description（描述）。

知识点列表：
{nodes_text}

请结合这两张图完成两件事：
1. 判断这道错题涉及上面列表中的哪些知识点，只写出节点名（node），每行一个，放在【涉及知识点】下面。
2. 结合这些知识点的 description，对照题目和用户的错误步骤进行讲解，指出错误原因并给出正确思路，放在【讲解】下面。

请严格按以下格式回复，不要省略两个标题：
【涉及知识点】
（此处每行一个知识点名称）
【讲解】
（此处为讲解正文。讲解中的数学公式请用 LaTeX：行内公式用 $...$，独立公式用 $$...$$，不要用代码块或纯符号堆砌。）"""

    content = [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": f"data:{image_question_mime};base64,{image_question_base64}"}},
        {"type": "image_url", "image_url": {"url": f"data:{image_solution_mime};base64,{image_solution_base64}"}},
    ]
    # 若当前模型不支持图像，可设置环境变量 LLM_VISION_MODEL 指定支持视觉的模型
    model = os.getenv("LLM_VISION_MODEL") or os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
    completion = await client.chat.completions.create(
        model=model,
        max_tokens=4096,
        messages=[{"role": "user", "content": content}],
        temperature=0.3,
    )
    raw = (completion.choices[0].message.content or "").strip()
    knowledge_points = []
    explanation = raw
    m_kw = re.search(r"【涉及知识点】\s*(.*?)(?=【讲解】|$)", raw, re.DOTALL)
    m_ex = re.search(r"【讲解】\s*(.*)$", raw, re.DOTALL)
    if m_kw:
        block = m_kw.group(1).strip()
        knowledge_points = [ln.strip() for ln in block.split("\n") if ln.strip()]
    if m_ex:
        explanation = m_ex.group(1).strip()
    matched = match_knowledge_to_nodes(knowledge_points, nodes)
    return {"explanation": explanation, "knowledge_points": knowledge_points, "matched_nodes": matched}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/view-pdf/<pdf_id>")
def view_pdf(pdf_id: str):
    """PDF 查看页，支持 ?page=N 定位到指定页。"""
    page = request.args.get("page", "1", type=str)
    try:
        page_num = max(1, int(page))
    except ValueError:
        page_num = 1
    path = UPLOAD_FOLDER / f"{pdf_id}.pdf"
    if not path.is_file():
        return "PDF 不存在或已过期", 404
    return render_template("viewer.html", pdf_id=pdf_id, page=page_num)


@app.route("/view-pdf/<pdf_id>/file")
def view_pdf_file(pdf_id: str):
    """返回 PDF 文件流，供前端 PDF.js 加载。"""
    path = UPLOAD_FOLDER / f"{pdf_id}.pdf"
    if not path.is_file():
        return "PDF 不存在或已过期", 404
    return send_file(path, mimetype="application/pdf", as_attachment=False)


@app.route("/api/download/<pdf_id>/markdown")
def download_markdown(pdf_id: str):
    """下载已保存的思维导图 Markdown 文件到本地。"""
    path = MARKDOWN_FOLDER / f"{pdf_id}.md"
    if not path.is_file():
        return jsonify({"ok": False, "error": "文件不存在或已过期"}), 404
    return send_file(
        path,
        mimetype="text/markdown",
        as_attachment=True,
        download_name=f"mindmap-{pdf_id}.md",
    )


def _normalize_llm_error(err_msg: str, fallback: str) -> str:
    """将 LLM 异常转为用户可读提示。"""
    err_lower = err_msg.lower()
    if "arrearage" in err_lower or "overdue" in err_lower or ("access denied" in err_lower and "good standing" in err_lower):
        return "账户欠费或状态异常：请检查 API 服务商账户余额与账单，完成充值后再试。"
    if "401" in err_msg or "Incorrect API key" in err_msg or "invalid_api_key" in err_lower:
        return "API Key 无效或已过期，请检查环境变量 LLM_API_KEY 或服务商控制台。"
    if "429" in err_msg or "rate" in err_lower or "quota" in err_lower:
        return "请求过于频繁或配额已用尽，请稍后再试或检查账户配额。"
    if "connection" in err_lower or "timeout" in err_lower or "network" in err_lower or "connect" in err_lower:
        return "网络连接失败（无法访问 API）。请检查网络与代理。原始错误：" + err_msg
    return fallback or err_msg


async def _process_one_pdf(
    client: AsyncOpenAI,
    path: Path,
    pdf_id: str,
    text: str,
    per_page: list,
    base_url: str,
    t0: float,
    t1: float,
) -> dict:
    """异步处理单个 PDF：调用 LLM 生成思维导图并落盘，返回单文件结果。"""
    try:
        markdown = await text_to_mindmap_markdown(client, text, per_page=per_page)
        t2 = time.perf_counter()
        if not markdown:
            markdown = "# 文档概要\n\n（模型未返回有效结构）"
        markdown = markdown_add_links(markdown, pdf_id, per_page, base_url=base_url)
        save_markdown(markdown, pdf_id)
        nodes = extract_nodes_from_markdown(markdown)
        ensure_nodes_full_links(nodes, pdf_id, base_url)
        save_nodes(nodes, pdf_id)
        t3 = time.perf_counter()
        timings = {
            "pdf_extract": round(t1 - t0, 2),
            "api_call": round(t2 - t1, 2),
            "add_links": round(t3 - t2, 2),
            "total_backend": round(t3 - t0, 2),
        }
        return {
            "ok": True,
            "markdown": markdown,
            "pdf_id": pdf_id,
            "timings": timings,
            "nodes": nodes,
        }
    except Exception as e:
        path.unlink(missing_ok=True)
        err_msg = _normalize_llm_error(str(e).strip(), f"调用模型失败：{e}")
        return {"ok": False, "pdf_id": pdf_id, "error": err_msg}


async def _upload_async(tasks_data: list, base_url: str):
    """在事件循环中执行多文件 LLM 调用，返回可 jsonify 的 dict。"""
    client = get_async_llm_client()
    if len(tasks_data) == 1:
        path, pdf_id, text, per_page, t0, t1 = tasks_data[0]
        return await _process_one_pdf(client, path, pdf_id, text, per_page, base_url, t0, t1)
    results = await asyncio.gather(
        *[_process_one_pdf(client, path, pdf_id, text, per_page, base_url, t0, t1)
          for path, pdf_id, text, per_page, t0, t1 in tasks_data],
        return_exceptions=True,
    )
    out = []
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            path, pdf_id, *_ = tasks_data[i]
            path.unlink(missing_ok=True)
            out.append({"ok": False, "pdf_id": pdf_id, "error": _normalize_llm_error(str(r), str(r))})
        else:
            out.append(r)
    return {"ok": True, "results": out}


@app.route("/api/upload", methods=["POST"])
def upload_and_extract():
    """支持单文件或多文件上传；异步 LLM 调用通过 asyncio.run 执行，避免 Flask 开发服务器对 async 视图兼容问题。"""
    try:
        file_list = request.files.getlist("file")
        if not file_list:
            single = request.files.get("file")
            if single and single.filename:
                file_list = [single]
        if not file_list or not any(f.filename for f in file_list):
            return jsonify({"ok": False, "error": "未选择文件"}), 400

        pdf_files = []
        for f in file_list:
            fn = (f.filename or "").lower()
            if not fn:
                continue
            if not (fn.endswith(".pdf") or fn.endswith(".jpg") or fn.endswith(".jpeg")):
                return jsonify({"ok": False, "error": "仅支持 .pdf / .jpg / .jpeg，请勿混传其他类型"}), 400
            if fn.endswith(".pdf"):
                pdf_files.append(f)

        if not pdf_files:
            return jsonify({
                "ok": False,
                "error": "思维导图生成仅支持 PDF 文件。您上传的是图片，可用于下方「错题分析」上传题目或解题步骤。",
            }), 400

        base_url = (request.host_url or "").rstrip("/") or "http://127.0.0.1:5000"
        tasks_data = []
        for f in pdf_files:
            pdf_id = str(uuid.uuid4())
            path = UPLOAD_FOLDER / f"{pdf_id}.pdf"
            t0 = time.perf_counter()
            try:
                f.save(str(path))
                text = extract_text_from_pdf(path)
                text = filter_personal_info_from_text(text) or text
                per_page = extract_text_per_page(path)
                per_page = [(pn, filter_personal_info_from_text(t) or t) for pn, t in per_page]
            except Exception as e:
                path.unlink(missing_ok=True)
                return jsonify({"ok": False, "error": f"读取 PDF 失败：{str(e)}"}), 500
            t1 = time.perf_counter()
            if not text or len(text) < 10:
                path.unlink(missing_ok=True)
                return jsonify({"ok": False, "error": "未能从 PDF 中提取到有效文字"}), 400
            tasks_data.append((path, pdf_id, text, per_page, t0, t1))

        result = asyncio.run(_upload_async(tasks_data, base_url))

        if len(tasks_data) == 1:
            if not result.get("ok"):
                return jsonify({"ok": False, "error": result.get("error", "处理失败")}), 500
            return jsonify(result)
        return jsonify(result)
    except Exception as e:
        return jsonify({"ok": False, "error": f"上传处理异常：{str(e)}"}), 500


def _read_image_file(file) -> tuple[bytes, str]:
    """读取上传的图片，返回 (原始字节, mime)。"""
    data = file.read()
    if len(data) > 8 * 1024 * 1024:
        raise ValueError("图片大小不能超过 8MB")
    mime = file.content_type or "image/jpeg"
    if mime == "application/octet-stream":
        mime = "image/jpeg"
    return data, mime


def _compress_image_for_api(data: bytes, mime: str, max_side: int = 1024, quality: int = 82) -> tuple[str, str]:
    """
    将图片缩放到最长边 max_side、压缩为 JPEG，减小请求体，避免外部 API 返回 413。
    返回 (base64, "image/jpeg")。
    """
    img = Image.open(io.BytesIO(data))
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    elif img.mode != "RGB":
        img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > max_side:
        ratio = max_side / max(w, h)
        new_size = (int(w * ratio), int(h * ratio))
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), "image/jpeg"


@app.route("/api/analyze-mistake", methods=["POST"])
def analyze_mistake():
    """上传题目图 + 错误解题步骤图，结合当前思维导图的知识点列表，由 AI 分析并讲解。"""
    try:
        file_question = request.files.get("image_question") or request.files.get("question")
        file_solution = request.files.get("image_solution") or request.files.get("solution")
        if not file_question or not file_question.filename:
            return jsonify({"ok": False, "error": "请上传题目图片"}), 400
        if not file_solution or not file_solution.filename:
            return jsonify({"ok": False, "error": "请上传错误解题步骤图片"}), 400
        pdf_id = (request.form.get("pdf_id") or "").strip()
        if not pdf_id:
            return jsonify({"ok": False, "error": "缺少 pdf_id，请先上传 PDF 并生成思维导图"}), 400
        nodes = load_nodes(pdf_id)
        if not nodes:
            return jsonify({"ok": False, "error": "未找到该 PDF 对应的知识点列表，请先生成思维导图"}), 400
        allowed = ("image/jpeg", "image/jpg", "image/png", "image/webp", "image/gif")
        for name, f in [("题目", file_question), ("解题步骤", file_solution)]:
            m = f.content_type or ""
            if m not in allowed and not (f.filename or "").lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif")):
                return jsonify({"ok": False, "error": f"{name}请上传图片（jpg/png/webp/gif）"}), 400
        raw_q, mime_q = _read_image_file(file_question)
        raw_s, mime_s = _read_image_file(file_solution)
        b64_q, mime_q = _compress_image_for_api(raw_q, mime_q)
        b64_s, mime_s = _compress_image_for_api(raw_s, mime_s)
        client = get_async_llm_client()
        out = asyncio.run(analyze_mistake_with_ai(client, b64_q, mime_q, b64_s, mime_s, nodes))
        return jsonify({"ok": True, **out})
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"ok": False, "error": f"错题分析失败：{str(e)}"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
