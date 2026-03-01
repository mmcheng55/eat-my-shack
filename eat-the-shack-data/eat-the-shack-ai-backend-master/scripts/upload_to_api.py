"""
模拟其他后端：将 data 文件夹内的 slide1 PDF 与两张 PNG 上传到本机 FastAPI 服务。
用法：在项目根目录执行  py scripts/upload_to_api.py
      或  cd "c:\\Users\\ROG\\Desktop\\Hack the east" && py scripts/upload_to_api.py
"""
import os
import sys
from pathlib import Path

# 项目根目录（脚本在 scripts/ 下时，上级即根目录）
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
# 可通过环境变量覆盖，例如 set API_BASE=http://127.0.0.1:8001
API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")


def find_files():
    """在 data 下找 1 个 slide1 相关 PDF 和 2 个 PNG。"""
    if not DATA_DIR.is_dir():
        print(f"错误：未找到文件夹 {DATA_DIR}")
        print("请创建 data 文件夹并放入：1 个 PDF（如 slide1.pdf）和 2 张 PNG")
        sys.exit(1)

    pdfs = list(DATA_DIR.glob("**/slide1*.pdf")) or list(DATA_DIR.glob("*.pdf"))
    pngs = list(DATA_DIR.glob("*.png"))

    if not pdfs:
        print(f"错误：在 {DATA_DIR} 下未找到 slide1 或任意 PDF 文件")
        sys.exit(1)
    if len(pngs) < 2:
        print(f"错误：在 {DATA_DIR} 下需要至少 2 张 PNG，当前只有 {len(pngs)} 张")
        sys.exit(1)

    pdf_path = pdfs[0]
    png1, png2 = pngs[0], pngs[1]
    return pdf_path, png1, png2


def main():
    try:
        import httpx
    except ImportError:
        print("请先安装: py -m pip install httpx")
        sys.exit(1)

    pdf_path, png1_path, png2_path = find_files()
    print(f"PDF: {pdf_path.name}")
    print(f"PNG1: {png1_path.name}, PNG2: {png2_path.name}")
    print()

    with httpx.Client(timeout=120.0) as client:
        # 1. 上传 PDF -> 思维导图 Markdown
        print("1. 上传 PDF 到 /mindmap ...")
        with open(pdf_path, "rb") as f:
            r = client.post(
                f"{API_BASE}/mindmap",
                files={"file": (pdf_path.name, f, "application/pdf")},
            )
        r.raise_for_status()
        data = r.json()
        pdf_id = data["pdf_id"]
        print(f"   成功，pdf_id = {pdf_id}")
        print(f"   markdown 长度: {len(data.get('markdown', ''))} 字符")
        print()

        # 2. 上传两张 PNG + pdf_id -> 错题分析 JSON
        print("2. 上传两张 PNG 到 /analyze-mistake ...")
        with open(png1_path, "rb") as f1, open(png2_path, "rb") as f2:
            r2 = client.post(
                f"{API_BASE}/analyze-mistake",
                data={"pdf_id": pdf_id},
                files={
                    "image_question": (png1_path.name, f1, "image/png"),
                    "image_solution": (png2_path.name, f2, "image/png"),
                },
            )
        r2.raise_for_status()
        result = r2.json()
        print("   成功，返回 JSON 结构：")
        print(f"   - content.markdown 长度: {len(result.get('content', {}).get('markdown', ''))} 字符")
        print(f"   - content.latex 公式数: {len(result.get('content', {}).get('latex', []))}")
        print(f"   - similar_node 数量: {len(result.get('similar_node', []))}")
        print()
        out_file = DATA_DIR / "analyze_result.json"
        import json
        out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"完整返回 JSON 已写入: {out_file}")


if __name__ == "__main__":
    main()
