# PDF Mindmap & Mistake Analysis API

This document describes the PDF processing and mistake analysis features converted from the **eat-the-shack-ai-backend** Flask implementation to FastAPI.

## Overview

The system provides two main capabilities:

1. **PDF to Mindmap**: Convert PDF documents into structured mindmaps using AI
2. **Mistake Analysis**: Analyze wrong answers using AI vision, connecting them to knowledge points from mindmaps

## Architecture

### Components

- **pdf_service.py**: PDF text extraction, mindmap generation, file management
- **mistake_service.py**: AI vision-based mistake analysis, LaTeX extraction
- **api.py**: FastAPI endpoints exposing these services

### Data Flow

```
PDF Upload → Text Extraction → AI Processing → Mindmap Markdown → Save to Disk
                                                     ↓
                                                 Node Extraction
                                                     ↓
Question Image + Solution Image → AI Vision Analysis → Knowledge Point Matching
```

## API Endpoints

### 1. Generate Mindmap from PDF

**Endpoint**: `POST /mindmap`

**Description**: Upload a PDF file and generate a structured mindmap using AI.

**Request**:
```bash
curl -X POST "http://localhost:8080/mindmap" \
  -F "file=@document.pdf"
```

**Response**:
```json
{
  "markdown": "# Document Title\n\n## Section 1\n...",
  "pdf_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Features**:
- Extracts text from PDF
- Filters personal information (names, phone numbers, IDs)
- Generates structured markdown with hierarchy (#, ##, ###)
- Annotates page numbers for each section
- Creates navigable links to specific PDF pages
- Saves mindmap and knowledge nodes to disk

**Storage**:
- PDF: `uploads/{pdf_id}.pdf`
- Mindmap: `saved_markdown/{pdf_id}.md`
- Nodes: `saved_markdown/{pdf_id}_nodes.json`

### 2. Analyze Wrong Answer

**Endpoint**: `POST /analyze-mistake`

**Description**: Analyze a wrong answer by comparing question and solution images against knowledge points from a previously generated mindmap.

**Request**:
```bash
curl -X POST "http://localhost:8080/analyze-mistake" \
  -F "image_question=@question.png" \
  -F "image_solution=@wrong_solution.png" \
  -F "pdf_id=550e8400-e29b-41d4-a716-446655440000" \
  -F "callback_url=http://example.com/callback"  # Optional
```

**Response**:
```json
{
  "content": {
    "markdown": "## 分析\n\n这道题主要涉及...\n\n正确做法是 $x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}$",
    "latex": [
      "x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}",
      "ax^2 + bx + c = 0"
    ]
  },
  "similar_node": [
    {
      "index": 1,
      "description": "二次方程求根公式：用于求解形如 ax²+bx+c=0 的方程"
    },
    {
      "index": 2,
      "description": "判别式：Δ = b²-4ac，判断根的性质"
    }
  ]
}
```

**Features**:
- AI vision model analyzes both images
- Compares against knowledge nodes from mindmap
- Identifies relevant concepts
- Provides detailed explanation
- Extracts LaTeX formulas from explanation
- Optional callback URL for result notification

**Image Requirements**:
- Formats: PNG, JPEG, WEBP, GIF
- Max size: 8MB per image
- Automatically compressed to reduce API payload

### 3. View/Download PDF

**GET /view-pdf/{pdf_id}/file** - Download/view original PDF
**GET /download/{pdf_id}/markdown** - Download mindmap Markdown

### 4. Additional Endpoints

**GET /** - Service information and feature list
**GET /health** - Health check endpoint

## Configuration

### Environment Variables

```bash
# LLM Configuration (for mindmap generation and analysis)
LLM_BASE_URL=https://api.featherless.ai/v1
LLM_API_KEY=your_api_key_here
LLM_MODEL=openai/gpt-oss-20b
LLM_VISION_MODEL=openai/gpt-4-vision  # For image analysis
LLM_TIMEOUT=120

# Neo4j Configuration (for knowledge graph)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=neo4j123
```

### LLM Models

The system uses two types of models:

1. **Text Generation** (mindmap creation): Default `openai/gpt-oss-20b`
2. **Vision Model** (mistake analysis): Default `openai/gpt-4-vision`

You can override these with environment variables.

## Usage Examples

### Python Client

```python
import requests
from pathlib import Path

BASE_URL = "http://localhost:8080"

# 1. Upload PDF and generate mindmap
with open("lecture.pdf", "rb") as f:
    response = requests.post(
        f"{BASE_URL}/mindmap",
        files={"file": ("lecture.pdf", f, "application/pdf")}
    )
    result = response.json()
    pdf_id = result["pdf_id"]
    print(f"Generated mindmap for PDF: {pdf_id}")

# 2. Analyze a wrong answer
with open("question.png", "rb") as q, open("solution.png", "rb") as s:
    response = requests.post(
        f"{BASE_URL}/analyze-mistake",
        files={
            "image_question": ("question.png", q, "image/png"),
            "image_solution": ("solution.png", s, "image/png")
        },
        data={"pdf_id": pdf_id}
    )
    analysis = response.json()
    print(f"Explanation: {analysis['content']['markdown']}")
    print(f"Related concepts: {len(analysis['similar_node'])}")

# 3. Download mindmap
response = requests.get(f"{BASE_URL}/download/{pdf_id}/markdown")
Path("mindmap.md").write_bytes(response.content)
```

### JavaScript Client

```javascript
// 1. Upload PDF
const formData = new FormData();
formData.append('file', pdfFile);

const mindmapResponse = await fetch('http://localhost:8080/mindmap', {
  method: 'POST',
  body: formData
});
const { pdf_id, markdown } = await mindmapResponse.json();

// 2. Analyze mistake
const mistakeFormData = new FormData();
mistakeFormData.append('image_question', questionImage);
mistakeFormData.append('image_solution', solutionImage);
mistakeFormData.append('pdf_id', pdf_id);

const analysisResponse = await fetch('http://localhost:8080/analyze-mistake', {
  method: 'POST',
  body: mistakeFormData
});
const analysis = await analysisResponse.json();
```

## Knowledge Node Structure

Each mindmap generates a list of knowledge nodes stored in `saved_markdown/{pdf_id}_nodes.json`:

```json
[
  {
    "node": "Quadratic Equations",
    "description": "Equations of form ax²+bx+c=0",
    "level": 2,
    "page": 3,
    "link": "http://localhost:8080/view-pdf/{pdf_id}?page=3"
  },
  {
    "node": "Discriminant",
    "description": "Δ = b²-4ac determines nature of roots",
    "level": 3,
    "page": 3,
    "link": "http://localhost:8080/view-pdf/{pdf_id}?page=3"
  }
]
```

## Privacy & Security

### Personal Information Filtering

The system automatically filters personal information from PDFs:

- Names (姓名)
- ID numbers (身份证号)
- Phone numbers (电话/手机)
- Addresses (住址/地址)
- Email addresses (邮箱)
- Birth dates (出生日期)
- Other personal details

This filtering happens at two stages:
1. **Text extraction**: Removes lines containing personal info keywords
2. **Mindmap generation**: Removes headings/sections about personal information

### Image Compression

Images are automatically compressed before sending to AI:
- Resized to max 1024px longest edge
- Converted to JPEG with 82% quality
- Reduces API payload size and costs

## Error Handling

### Common Errors

**400 Bad Request**:
- Invalid file format (not PDF or image)
- Missing required fields
- PDF text extraction failed
- Image too large (>8MB)

**404 Not Found**:
- PDF ID not found
- Mindmap not generated yet
- File expired or deleted

**500 Internal Server Error**:
- LLM API failure
- Text extraction error
- Image processing error

### LLM Error Normalization

The system normalizes LLM errors into user-friendly messages:
- Account balance issues
- Invalid API key
- Rate limiting
- Network connection problems

## Integration with Knowledge Graph

The PDF mindmap system integrates with the existing knowledge graph:

1. **PDF → Mindmap**: Generate structured knowledge from PDFs
2. **Mindmap → Graph**: Extract concepts and save to Neo4j
3. **Wrong Answer**: Track mistakes and find knowledge gaps
4. **Mistake Analysis**: Connect wrong answers to mindmap concepts

### Workflow Example

```python
# 1. Upload PDF and generate mindmap
pdf_id = upload_pdf("statistics_textbook.pdf")

# 2. Extract concepts from mindmap and save to graph
markdown = get_mindmap(pdf_id)
concepts = extract_concepts(markdown)
save_to_graph(concepts, user_id="student123")

# 3. Student gets a question wrong
analyze_mistake(
    question_img="question_5.png",
    solution_img="wrong_solution_5.png",
    pdf_id=pdf_id
)
# Returns: Related to "Normal Distribution", "Z-Score"

# 4. Record wrong answer in graph
record_wrong_answer(user_id="student123", concept="Normal Distribution")

# 5. Find knowledge gaps
cluster = find_connected_wrong_nodes(
    user_id="student123",
    recent_wrong="Normal Distribution",
    max_depth=3
)
# Returns: Path through related concepts student has struggled with
```

## Performance Considerations

### Processing Times

- **PDF upload**: 1-5 seconds (depends on size)
- **Mindmap generation**: 10-30 seconds (LLM processing)
- **Mistake analysis**: 5-15 seconds (vision model)

### Optimization Tips

1. **Batch Processing**: Process multiple PDFs asynchronously
2. **Caching**: Cache frequently accessed mindmaps
3. **Image Pre-processing**: Compress images before upload
4. **Timeout Settings**: Adjust `LLM_TIMEOUT` for complex documents

### Storage Management

Files are stored persistently:
- **PDFs**: `uploads/{pdf_id}.pdf`
- **Mindmaps**: `saved_markdown/{pdf_id}.md`
- **Nodes**: `saved_markdown/{pdf_id}_nodes.json`

Consider implementing:
- Automatic cleanup of old files
- Cloud storage integration (S3, Azure Blob)
- Database storage for metadata

## Demo Script

Use the provided demo script to test the API:

```bash
python scripts/demo_pdf_api.py
```

Or import functions for interactive testing:

```python
from scripts.demo_pdf_api import *

# Generate mindmap
pdf_id = test_mindmap_generation("sample/lecture.pdf")

# Download markdown
test_download_markdown(pdf_id)

# Analyze mistake
test_mistake_analysis(pdf_id, "question.png", "solution.png")
```

## Reference Implementation

This FastAPI implementation is converted from the original Flask app in:
- **eat-the-shack-ai-backend-master/src/app.py** (Flask routes)
- **eat-the-shack-ai-backend-master/src/api.py** (FastAPI endpoints)
- **eat-the-shack-ai-backend-master/src/service/** (Business logic)

The conversion maintains API compatibility while leveraging FastAPI's features:
- Automatic OpenAPI documentation
- Type validation with Pydantic
- Async/await support
- Better performance

## Future Enhancements

Potential improvements:

1. **Real-time Processing**: WebSocket support for progress updates
2. **Batch Upload**: Process multiple PDFs in one request
3. **Collaborative Mindmaps**: Merge multiple PDFs into one mindmap
4. **Advanced Vision**: OCR for handwritten solutions
5. **Multilingual Support**: Better handling of mixed-language content
6. **Video Support**: Generate mindmaps from lecture videos
7. **Interactive Editor**: Edit and refine mindmaps via API

## Support

For issues or questions:
- Check API docs: http://localhost:8080/docs
- Review logs for error details
- Verify environment variables are set correctly
- Test with sample files first

## License

Converted from eat-the-shack-ai-backend implementation.
