"""
Mistake analysis service: Analyze wrong answers using AI vision models.
Converted from eat-the-shack-ai-backend Flask implementation to FastAPI.
"""

import base64
import io
import json
import logging
import os
import re

from openai import AsyncOpenAI
from PIL import Image

from pdf_service import (
    get_async_llm_client,
    load_nodes,
    match_knowledge_to_nodes,
)

logger = logging.getLogger(__name__)


def _extract_latex_list(text: str) -> list[str]:
    """Extract all LaTeX from $...$ and $$...$$ in explanation text."""
    out = []
    for m in re.finditer(r"\$\$([\s\S]*?)\$\$|\$([^$]+)\$", text):
        out.append((m.group(1) or m.group(2) or "").strip())
    return out


def _compress_image_for_api(
    data: bytes, mime: str, max_side: int = 1024, quality: int = 82
) -> tuple[str, str]:
    """
    Resize image to max_side longest edge and compress as JPEG to reduce API request size.
    Returns (base64, "image/jpeg").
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


async def analyze_mistake_with_ai(
    client: AsyncOpenAI,
    image_question_base64: str,
    image_question_mime: str,
    image_solution_base64: str,
    image_solution_mime: str,
    nodes: list[dict],
) -> dict:
    """
    Send question image + wrong solution steps image with knowledge points to AI for analysis.
    Returns {"explanation": str, "knowledge_points": list[str], "matched_nodes": list[dict]}.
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
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:{image_question_mime};base64,{image_question_base64}"
            },
        },
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:{image_solution_mime};base64,{image_solution_base64}"
            },
        },
    ]

    model = os.getenv("LLM_VISION_MODEL") or os.getenv(
        "LLM_MODEL", "openai/gpt-oss-20b"
    )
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
    return {
        "explanation": explanation,
        "knowledge_points": knowledge_points,
        "matched_nodes": matched,
    }


async def analyze_mistake_with_user_concepts(
    image_question_bytes: bytes,
    image_solution_bytes: bytes,
    mime_question: str,
    mime_solution: str,
    user_concepts: list[dict],
) -> dict:
    """Analyze mistake using AI vision model with user's graph concepts.

    Compares question and solution images against user's knowledge graph concepts.
    For empty graphs, provides general analysis without concept matching.

    Reference implementation: eat-the-shack-ai-backend-master/src/app.py::analyze_mistake_with_ai()
    That function uses:
    - Compressed base64 images sent to vision model
    - Structured prompt with knowledge points list
    - Parsing of 【涉及知识点】 and 【讲解】 sections
    - Matching mentioned concepts back to node list

    Args:
        image_question_bytes: Question image bytes
        image_solution_bytes: Solution image bytes
        mime_question: MIME type of question image
        mime_solution: MIME type of solution image
        user_concepts: List of concept dicts from user's graph (can be empty)

    Returns:
        dict with keys: explanation, latex, related_concepts
    """
    if (
        len(image_question_bytes) > 8 * 1024 * 1024
        or len(image_solution_bytes) > 8 * 1024 * 1024
    ):
        raise ValueError("单张图片大小不能超过 8MB")

    b64_q, mime_q = _compress_image_for_api(image_question_bytes, mime_question)
    b64_s, mime_s = _compress_image_for_api(image_solution_bytes, mime_solution)

    logger.info(
        f"Image sizes - question: {len(b64_q)} bytes, solution: {len(b64_s)} bytes"
    )
    logger.info(f"Image mimes - question: {mime_q}, solution: {mime_s}")

    # Build concept list for prompt (can be empty)
    if user_concepts:
        concept_list = "\n".join(
            f'  {{"id": {i+1}, "name": "{c.get("name", "")}", "definition": "{c.get("definition", "")[:100]}..."}}'
            for i, c in enumerate(
                user_concepts[:50]
            )  # Limit to 50 concepts to avoid token limit
        )
        prompt = f"""You are an expert tutor analyzing a student's mistake. You have two images:
1. The original question/problem
2. The student's incorrect solution attempt

The student has learned these concepts (JSON array):
[
{concept_list}
]

Analyze the mistake and respond with ONLY a valid JSON object in this exact format:
{{
  "related_concept_ids": [1, 3, 5],
  "explanation": "Detailed explanation in Chinese. Identify the error, explain why it's wrong, and provide the correct approach. Use LaTeX for math: inline formulas with $...$ and display formulas with $$...$$",
  "key_points": ["Point 1", "Point 2", "Point 3"]
}}

Requirements:
- related_concept_ids: Array of concept IDs from the list above that are relevant to this problem
- explanation: Clear, detailed explanation in Chinese with LaTeX math formulas
- key_points: 2-5 key learning points from this mistake
- Return ONLY valid JSON, no markdown code blocks, no extra text"""
    else:
        prompt = """You are an expert tutor analyzing a student's mistake. You have two images:
1. The original question/problem
2. The student's incorrect solution attempt

Analyze the mistake and respond with ONLY a valid JSON object in this exact format:
{{
  "related_concepts": ["Concept 1", "Concept 2"],
  "explanation": "Detailed explanation in Chinese. Identify the error, explain why it's wrong, and provide the correct approach. Use LaTeX for math: inline formulas with $...$ and display formulas with $$...$$",
  "key_points": ["Point 1", "Point 2", "Point 3"]
}}

Requirements:
- related_concepts: Array of concept names relevant to this problem
- explanation: Clear, detailed explanation in Chinese with LaTeX math formulas
- key_points: 2-5 key learning points from this mistake
- Return ONLY valid JSON, no markdown code blocks, no extra text"""

    content = [
        {"type": "text", "text": prompt},
        {
            "type": "image_url",
            "image_url": {"url": f"data:{mime_q};base64,{b64_q}"},
        },
        {
            "type": "image_url",
            "image_url": {"url": f"data:{mime_s};base64,{b64_s}"},
        },
    ]

    client = get_async_llm_client()
    model = os.getenv("LLM_VISION_MODEL") or os.getenv(
        "LLM_MODEL", "openai/gpt-oss-20b"
    )
    logger.info(f"Using vision model: {model}")
    logger.info(f"Sending {len(content)} content items to AI")

    completion = await client.chat.completions.create(
        model=model,
        max_tokens=4096,
        messages=[
            {
                "role": "system",
                "content": "You are an expert tutor. Always respond with valid JSON only, no markdown formatting.",
            },
            {"role": "user", "content": content},
        ],
        temperature=0.3,
    )

    raw = (completion.choices[0].message.content or "").strip()
    logger.info(f"AI response length: {len(raw)} chars")
    logger.info(f"AI response preview: {raw[:300]}")

    # Parse JSON response
    try:
        # Remove markdown code blocks if present
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\s*\n", "", raw)
            raw = re.sub(r"\n```\s*$", "", raw)

        result = json.loads(raw)
        logger.info(f"Successfully parsed JSON response")

        # Extract related concepts
        related_concepts = []
        if user_concepts:
            # Map concept IDs back to concept objects
            concept_ids = result.get("related_concept_ids", [])
            for concept_id in concept_ids:
                idx = concept_id - 1  # IDs are 1-based
                if 0 <= idx < len(user_concepts):
                    c = user_concepts[idx]
                    related_concepts.append(
                        {
                            "name": c.get("name", ""),
                            "definition": c.get("definition", ""),
                        }
                    )
        else:
            # Use concept names from result
            concept_names = result.get("related_concepts", [])
            related_concepts = [
                {"name": name, "definition": ""} for name in concept_names
            ]

        explanation = result.get("explanation", "")
        latex_list = _extract_latex_list(explanation)

        return {
            "explanation": explanation,
            "latex": latex_list,
            "related_concepts": related_concepts,
            "key_points": result.get("key_points", []),
        }

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON response: {e}")
        logger.error(f"Raw response: {raw}")

        # Fallback: treat as plain text
        explanation = raw
        latex_list = _extract_latex_list(explanation)

        return {
            "explanation": explanation,
            "latex": latex_list,
            "related_concepts": [],
            "key_points": [],
        }
