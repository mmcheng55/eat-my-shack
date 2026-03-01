# PDF 内容提取 → 思维导图

上传 PDF 文件，通过 featherless.ai API（openai/gpt-oss-20b）提取内容并生成思维导图展示。

## 运行方式

1. 安装依赖（在项目目录下）：

   ```bash
   py -m pip install -r requirements.txt
   ```

2. 启动网站：

   ```bash
   py app.py
   ```

3. 浏览器打开：<http://127.0.0.1:5000>

## 功能说明

- **上传 PDF**：支持点击选择或拖拽上传，仅支持 `.pdf`，建议使用可选中文本的 PDF。
- **内容提取**：后端用 AI 模型（默认 openai/gpt-oss-20b）将 PDF 文本整理成层级结构（Markdown）。
- **思维导图**：前端用 Markmap 将 Markdown 渲染为可交互思维导图。

## 配置

- **API**：默认使用 [featherless.ai](https://api.featherless.ai)，模型为 openai/gpt-oss-20b。
- **API Key**：优先从环境变量 `LLM_API_KEY` 读取；未设置时使用代码中的默认 Key。
- **API 地址**：可通过 `LLM_BASE_URL` 覆盖（默认 `https://api.featherless.ai/v1`）。
- **模型**：可通过 `LLM_MODEL` 覆盖（默认 `openai/gpt-oss-20b`）。

示例（PowerShell）：
```powershell
$env:LLM_API_KEY = "你的Key"
py app.py
```

## 出现「Failed to fetch」时

表示浏览器连不上本机上的网站服务，请依次检查：

1. **是否已启动服务**：在项目目录执行 `py app.py`，看到 `Running on http://127.0.0.1:5000` 后再操作页面。
2. **是否用正确地址打开**：在浏览器地址栏输入 **http://127.0.0.1:5000** 或 **http://localhost:5000** 打开，不要用「打开本地 HTML 文件」的方式。
3. **端口是否被占用**：若 5000 被占用，可修改 `app.py` 最后一行为 `app.run(host="0.0.0.0", port=5001, debug=True)` 后，用 http://127.0.0.1:5001 访问。

## 调用 API 失败时

页面上会显示具体原因，常见情况：API Key 无效、网络连接失败、配额或限流等，请根据提示检查环境变量或服务商控制台。
