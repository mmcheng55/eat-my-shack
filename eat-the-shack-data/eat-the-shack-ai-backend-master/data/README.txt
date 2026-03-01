请在此文件夹放入：
1. 一个 PDF 文件（例如 slide1.pdf）
2. 两张 PNG 图片（用于错题分析：题目图 + 解题步骤图）

然后运行：py scripts/upload_to_api.py
（需先启动 API 服务：py -m uvicorn src.api:app --host 0.0.0.0 --port 8000）
