# LLM-Powered Semantic Concept Merging

## 🤖 Overview

The system now uses **DeepSeek via featherless.ai** to intelligently merge concepts that are semantically the same, even if they have different wording.

## 🎯 What It Does

Instead of only merging exact name matches like:
- ❌ "Machine Learning" ≠ "ML" (not merged before)
- ❌ "Neural Network" ≠ "Artificial Neural Network" (not merged before)

Now with LLM:
- ✅ "Machine Learning" = "ML" → **Merged!**
- ✅ "Neural Network" = "Artificial Neural Network" → **Merged!**
- ✅ "Definition" (in English) = "定义" (in Chinese) → **Can be merged if contextually same!**

## 🔧 Setup

### 1. Get Featherless.ai API Key

1. Sign up at https://featherless.ai/
2. Get your API key from the dashboard
3. Set environment variable:

```bash
export FEATHERLESS_API_KEY=your_api_key_here
```

Or add to `.env` file:
```bash
FEATHERLESS_API_KEY=your_api_key_here
```

### 2. Install Requirements

```bash
uv add requests
```

## 🚀 Usage

### With LLM (Recommended)

```python
from main import merge_and_save

merge_and_save(
    markdown_file="lecture.md",
    lecture_name="Lecture_01",
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="neo4j123",
    source_url="https://example.com/lecture1",
    use_llm_merge=True,  # Enable LLM matching
    featherless_api_key="your_key_here"  # Or set env var
)
```

### Without LLM (Fallback)

```python
merge_and_save(
    markdown_file="lecture.md",
    lecture_name="Lecture_01",
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="neo4j123",
    use_llm_merge=False  # Disable LLM, use simple string matching
)
```

## 📊 How It Works

### 1. LLM Comparison

For each new concept, the system:
1. Checks existing concepts of the same type
2. Sends both to DeepSeek LLM with this prompt:

```
Compare these two concepts and determine if they represent 
the same knowledge concept.

Concept 1:
- Name: Machine Learning
- Definition: A subset of AI that enables learning from data

Concept 2:
- Name: ML
- Definition: AI technique for pattern recognition

Consider:
1. Are these the same concept despite different wording?
2. Are they synonyms or abbreviations?
3. Do their definitions describe the same thing?

Respond with JSON: {"same": true/false, "confidence": 0.0-1.0}
```

### 2. Confidence Threshold

- Only merges if `confidence > 0.7`
- Lower confidence = treated as different concepts

### 3. Smart Caching

- LLM responses are cached during session
- Avoids redundant API calls
- Speeds up processing

### 4. Graceful Fallback

If LLM fails:
- Falls back to string similarity
- Checks abbreviations
- Checks substring containment
- Still provides useful merging

## 📈 Example Output

```bash
uv run python process_lecture.py
```

```
📖 Reading lecture.md...
✓ Extracted 40 concepts, 39 relationships
✓ Saved to Lecture_01_knowledge.json
🔄 Merging with Neo4j database...
🤖 Using LLM for semantic concept matching...
   ✓ Merged: 'ML' → 'Machine Learning' (confidence: 0.95)
   ✓ Merged: 'ANN' → 'Artificial Neural Network' (confidence: 0.92)
   ✓ Merged: 'DL' → 'Deep Learning' (confidence: 0.98)
   📊 Merged 3 concepts, added 37 new concepts
✓ Successfully merged with Neo4j!
```

## 🎨 Benefits

### Before (String Matching Only)
```
Concepts:
- Machine Learning (importance: 1)
- ML (importance: 1)
- machine learning (importance: 1)
Total: 3 separate concepts
```

### After (LLM Matching)
```
Concepts:
- Machine Learning (importance: 3, sources: [doc1, doc2, doc3])
Total: 1 merged concept with higher importance!
```

## ⚙️ Configuration

### Change Model

```python
from merger import LLMSemanticMatcher

matcher = LLMSemanticMatcher(
    api_key="your_key",
    model="deepseek-ai/DeepSeek-V3"  # or other models
)
```

### Adjust Confidence Threshold

Edit `merger.py`:
```python
if is_same and confidence > 0.7:  # Change 0.7 to your threshold
    return (True, confidence)
```

### API Configuration

- **Base URL**: https://api.featherless.ai/v1/chat/completions
- **Model**: deepseek-ai/DeepSeek-V3
- **Temperature**: 0.1 (deterministic)
- **Max Tokens**: 200 (enough for JSON response)
- **Timeout**: 30 seconds

## 🧪 Testing

Test semantic matching:

```python
from merger import LLMSemanticMatcher
from models import Concept

matcher = LLMSemanticMatcher(api_key="your_key")

c1 = Concept(name="Machine Learning", definition="AI learning from data")
c2 = Concept(name="ML", definition="Pattern recognition technique")

is_same, confidence = matcher.are_same_concept(c1, c2)
print(f"Same: {is_same}, Confidence: {confidence}")
```

## 💡 Tips

1. **Set API Key**: Always set `FEATHERLESS_API_KEY` environment variable
2. **Monitor Costs**: LLM calls cost tokens - cache is important
3. **Batch Processing**: Process multiple files to benefit from caching
4. **Fallback Works**: System still works without API key (string matching)
5. **Review Merges**: Check merge logs to verify LLM decisions

## 🔍 Debugging

Enable verbose logging:

```python
# In merger.py, the system already prints:
# - Which concepts were merged
# - Confidence scores
# - Number of merges vs new concepts
```

Check logs for:
- `✓ Merged: 'X' → 'Y' (confidence: 0.95)` - Successful merge
- `⚠️ LLM call failed` - API issues (falls back to string matching)
- `📊 Merged X concepts, added Y new concepts` - Summary

## 🎯 Use Cases

Perfect for:
- **Multilingual content** - Merge Chinese/English concepts
- **Abbreviations** - ML = Machine Learning
- **Synonyms** - Neural Net = Neural Network
- **Different phrasing** - Same concept, different words
- **Typos/variations** - Slightly different spellings

## 🚫 Limitations

- Requires API key and internet connection
- Adds latency (mitigated by caching)
- LLM might occasionally make mistakes (human review recommended)
- Cost scales with number of unique concepts

## 📝 Cost Estimation

With DeepSeek via Featherless.ai:
- ~200 tokens per comparison
- Cost: Very low (DeepSeek is highly cost-effective)
- Cache reduces redundant calls
- Typical doc: 40 concepts × 5 comparisons = ~40,000 tokens (~$0.01)
