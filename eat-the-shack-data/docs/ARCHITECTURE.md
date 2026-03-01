# System Architecture - LLM-Powered Knowledge Graph

```
┌─────────────────────────────────────────────────────────────────────┐
│                      INPUT: Markdown Lecture Files                   │
│  "**Machine Learning** is a field..."                               │
│  "**ML** refers to algorithms..."                                   │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    EXTRACTION (extractor.py)                         │
│  • Parse headings (topics)                                          │
│  • Extract definitions (**Term** is...)                             │
│  • Extract formulas ($...$)                                         │
│  • Build relationships                                              │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│              CONCEPTS (models.py)                                    │
│  Concept(name="Machine Learning", type="term", ...)                 │
│  Concept(name="ML", type="term", ...)                               │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│           SEMANTIC MATCHING (merger.py) ⭐ NEW!                     │
│                                                                      │
│  ┌──────────────────────────────────────────────────────┐          │
│  │         LLMSemanticMatcher                            │          │
│  │  1. Compare: "ML" vs "Machine Learning"              │          │
│  │  2. Call DeepSeek API via featherless.ai             │          │
│  │  3. Get confidence score (0.95)                      │          │
│  │  4. If > 0.7 → MERGE!                                │          │
│  └──────────────────────────────────────────────────────┘          │
│                                                                      │
│  Result: "Machine Learning" (importance: 2)                         │
│          sources: [url1, url2]                                      │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│           GRAPH MANAGEMENT (graph_manager.py)                        │
│                                                                      │
│  MERGE (c:Concept {name: "Machine Learning"})                       │
│  ON CREATE SET c.importance = 1                                     │
│  ON MATCH SET c.importance = c.importance + 1                       │
└────────────────────────┬────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      NEO4J GRAPH DATABASE                            │
│                                                                      │
│     (Machine Learning)─[CONTAINS]→(Neural Network)                  │
│           │                                                          │
│      importance: 2                                                   │
│      sources: [url1, url2]                                          │
│      definition: "..."                                               │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
Markdown File → Extractor → Concepts → Semantic Matcher → Graph Manager → Neo4j
                   ↓           ↓              ↓               ↓           ↓
              Parse text   Dataclasses   LLM API call    MERGE query  Storage
```

## LLM Semantic Matching Process

```
┌─────────────────┐
│  New Concept:   │
│  "ML"          │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  For each existing concept:             │
│  Compare with LLMSemanticMatcher        │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  Build comparison prompt:                           │
│  "Compare these concepts:                           │
│   Concept 1: name='ML', def='...'                   │
│   Concept 2: name='Machine Learning', def='...'     │
│   Are they the same? Return JSON"                   │
└────────┬────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  POST to featherless.ai API             │
│  Model: deepseek-ai/DeepSeek-V3         │
└────────┬────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│  LLM Response:                           │
│  {                                       │
│    "same": true,                         │
│    "confidence": 0.95,                   │
│    "reason": "ML is abbreviation..."     │
│  }                                       │
└────────┬─────────────────────────────────┘
         │
         ▼
    confidence > 0.7?
         │
         ├─ Yes → MERGE concepts
         │        • Increment importance
         │        • Combine definitions
         │        • Accumulate sources
         │
         └─ No  → Keep separate
```

## Module Responsibilities

```
┌──────────────────┐
│   models.py      │  Data structures
│  - Concept       │  • name, definition, type
│  - Relationship  │  • importance, sources
│  - merge_with()  │  • Merge logic
└──────────────────┘

┌──────────────────┐
│  extractor.py    │  Markdown parsing
│  - Regex patterns│  • Headings: ^#{1,6}
│  - Hierarchy     │  • Definitions: **X** is Y
│  - Context       │  • Formulas: $...$
└──────────────────┘

┌──────────────────┐
│   merger.py      │  Semantic matching ⭐
│  - LLM matcher   │  • API calls
│  - Confidence    │  • Caching
│  - Fallback     │  • String similarity
└──────────────────┘

┌──────────────────┐
│graph_manager.py  │  Neo4j operations
│  - upsert_concept│  • MERGE queries
│  - save_graph    │  • Batch operations
│  - get_stats     │  • Statistics
└──────────────────┘

┌──────────────────┐
│    main.py       │  Orchestration
│  - merge_and_save│  • End-to-end flow
│  - Config        │  • Parameter handling
└──────────────────┘
```

## Configuration Flow

```
User sets API key
      ↓
Environment variable: FEATHERLESS_API_KEY
      ↓
merge_and_save(..., use_llm_merge=True, featherless_api_key=key)
      ↓
GraphManager(use_llm_merge, featherless_api_key)
      ↓
GraphMerger(use_llm, api_key)
      ↓
LLMSemanticMatcher(api_key)
      ↓
API calls to featherless.ai
```

## Example: Complete Flow

```
1. Input:
   "**Machine Learning** is AI field..."
   "**ML** refers to algorithms..."

2. Extraction:
   → Concept("Machine Learning", def="AI field...", importance=1)
   → Concept("ML", def="algorithms...", importance=1)

3. Semantic Matching:
   → LLM compares: ML vs Machine Learning
   → Response: {"same": true, "confidence": 0.95}
   → Decision: MERGE

4. Merging:
   → concept1.merge_with(concept2)
   → importance: 1 → 2
   → sources: [url1, url2]
   → definition: combined

5. Neo4j:
   → MERGE (c:Concept {name: "Machine Learning"})
   → ON MATCH SET c.importance = 2
   → Store merged concept

6. Output:
   ✓ Merged: 'ML' → 'Machine Learning' (confidence: 0.95)
   📊 Database has 1 concept with importance=2
```

## Performance Optimizations

1. **Caching**: Store LLM responses in memory
2. **Type Filtering**: Only compare concepts of compatible types
3. **Batch Operations**: Process multiple concepts efficiently
4. **Fallback**: Use string matching if API unavailable
5. **Connection Pooling**: Neo4j driver handles connections

## Error Handling

```
API Call Fails
    ↓
Exception caught
    ↓
Log warning
    ↓
Fallback to string similarity
    ↓
Continue processing
```

## Cost Optimization

- Cache responses (avoid redundant calls)
- Short prompts (~200 tokens)
- Batch similar comparisons
- Set appropriate confidence threshold
- Use fallback for obvious matches

---

**System is production-ready!** 🚀
