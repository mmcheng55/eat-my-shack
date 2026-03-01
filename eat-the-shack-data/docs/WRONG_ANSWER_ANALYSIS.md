# Wrong Answer Analysis Feature

## Overview

The wrong answer analysis feature helps identify knowledge gaps by tracking concepts that students struggle with and finding connections between problematic concepts. This creates personalized review paths based on the knowledge graph structure.

## How It Works

### 1. Recording Wrong Answers

When a student answers a question incorrectly, the system:
- Creates/updates a `WrongAnswer` node for that user and concept
- Tracks the count of times it was answered wrong
- Records timestamps (first and last wrong answer)

### 2. Finding Connected Clusters

When analyzing a recent wrong answer, the system:
- Identifies all previously wrong concepts for that user
- Finds shortest paths connecting the recent wrong concept to previous ones
- Builds a cluster of related concepts
- Suggests an ordered review path

### 3. Review Path Generation

The suggested review path is ordered by:
1. **Hierarchy level** - Start with fundamental concepts (h1, h2)
2. **Wrong count** - Prioritize frequently missed concepts
3. **Importance score** - Focus on high-importance concepts

## API Endpoints

### POST `/wrong-answer/analyze`

Analyze a wrong answer and get connected problematic concepts.

**Request:**
```json
{
  "user_id": "a28f3c5e-1234-5678-9abc-def012345678",
  "concept_name": "Normal Distribution",
  "max_depth": 3
}
```

**Response:**
```json
{
  "recent_node": "Normal Distribution",
  "connected_wrong_nodes": [
    "Chi-square Distribution",
    "Standard Normal Distribution"
  ],
  "connection_paths": [
    {
      "connected_concept": "Chi-square Distribution",
      "path_length": 2,
      "path_nodes": [
        "Normal Distribution",
        "Standard Normal Distribution",
        "Chi-square Distribution"
      ]
    }
  ],
  "suggested_review_path": [
    {
      "name": "Standard Normal Distribution",
      "type": "topic",
      "wrong_count": 2,
      "importance": 113.0,
      "hierarchy_level": 3
    },
    {
      "name": "Normal Distribution",
      "type": "topic",
      "wrong_count": 1,
      "importance": 183.0,
      "hierarchy_level": 3
    }
  ],
  "cluster_stats": {
    "total_nodes": 5,
    "nodes_with_wrong_answers": 3,
    "total_wrong_count": 6,
    "avg_importance": 150.5,
    "max_path_length": 2
  }
}
```

### POST `/wrong-answer/record`

Simply record a wrong answer without analysis.

**Request:**
```
POST /wrong-answer/record?user_id=UUID&concept_name=ConceptName
```

**Response:**
```json
{
  "status": "recorded",
  "user_id": "a28f3c5e-1234-5678-9abc-def012345678",
  "concept_name": "Normal Distribution"
}
```

## Python Usage Examples

### Direct API Calls

```python
import requests

API_URL = "http://localhost:8000"
USER_ID = "a28f3c5e-1234-5678-9abc-def012345678"

# Analyze wrong answer
response = requests.post(
    f"{API_URL}/wrong-answer/analyze",
    json={
        "user_id": USER_ID,
        "concept_name": "Normal Distribution",
        "max_depth": 3
    }
)
analysis = response.json()

# Print suggested review path
for concept in analysis['suggested_review_path']:
    print(f"Review: {concept['name']} (wrong {concept['wrong_count']} times)")
```

### Using GraphManager Directly

```python
from graph_manager import GraphManager

graph = GraphManager(
    "bolt://localhost:7687",
    "neo4j",
    "neo4j123"
)

# Record wrong answer
graph.record_wrong_answer(
    user_id="user123",
    concept_name="Normal Distribution"
)

# Analyze wrong answer cluster
cluster = graph.find_connected_wrong_nodes(
    user_id="user123",
    recent_wrong_concept="t-Distribution",
    max_depth=3
)

print(f"Found {cluster['cluster_stats']['total_nodes']} related concepts")
print(f"Review path: {[c['name'] for c in cluster['suggested_review_path']]}")
```

## Use Cases

### 1. Adaptive Learning Systems

```python
# After each quiz question
if answer_is_wrong:
    analysis = analyze_wrong_answer(user_id, concept_name)
    
    # Show student their knowledge gaps
    display_cluster_visualization(analysis['connection_paths'])
    
    # Generate review materials
    generate_review_quiz(analysis['suggested_review_path'])
```

### 2. Concept Dependency Detection

```python
# Find if student is missing prerequisite knowledge
analysis = analyze_wrong_answer(user_id, "Multiple Linear Regression")

# Check if foundational concepts are in the cluster
prerequisites = ['Normal Distribution', 'Chi-square Distribution']
missing_prerequisites = [
    c['name'] for c in analysis['suggested_review_path']
    if c['name'] in prerequisites and c['wrong_count'] > 0
]

if missing_prerequisites:
    recommend_remedial_content(missing_prerequisites)
```

### 3. Personalized Study Paths

```python
# Get all wrong answers for a user
analysis = analyze_wrong_answer(user_id, most_recent_wrong)

# Order by importance and hierarchy
study_path = sorted(
    analysis['suggested_review_path'],
    key=lambda x: (x['hierarchy_level'], -x['importance'])
)

# Create daily study schedule
for day, concept in enumerate(study_path[:7], 1):
    schedule_review(day, concept['name'])
```

## Algorithm Details

### Path Finding

Uses Neo4j's `shortestPath` algorithm to find connections:
```cypher
MATCH (recent:Concept {name: $recent_concept})
MATCH (previous:Concept)
WHERE previous.name IN $previous_names
MATCH path = shortestPath((recent)-[*..3]-(previous))
RETURN path
```

### Cluster Building

1. Start with the recent wrong concept
2. Find all previously wrong concepts for the user
3. Calculate shortest paths between them
4. Collect all nodes along these paths
5. Enrich with importance and hierarchy data

### Review Path Ordering

```python
ORDER BY 
  wrong_count DESC,      # Most frequently wrong first
  hierarchy_level ASC,   # Fundamentals before advanced
  importance DESC        # High-importance concepts prioritized
```

## Graph Schema

### Nodes

**WrongAnswer Node:**
```
(:WrongAnswer {
  user_id: string,
  concept_name: string,
  count: integer,
  first_wrong: datetime,
  last_wrong: datetime
})
```

### Relationships

```
(Concept)-[:HAS_WRONG_ANSWER]->(WrongAnswer)
```

## Demo Script

Run the demo script to see the feature in action:

```bash
# Make sure API is running first
python api.py

# In another terminal
python scripts/demo_wrong_answer_analysis.py
```

This will:
1. Simulate a student getting questions wrong
2. Analyze the wrong answer cluster
3. Display connection paths
4. Show suggested review path
5. Save full analysis to `outputs/wrong_answer_analysis.json`

## Best Practices

### 1. Set Appropriate Max Depth

- **max_depth=1**: Only direct neighbors (fast, limited scope)
- **max_depth=2**: Good balance for most use cases
- **max_depth=3**: Comprehensive, may be slow for large graphs
- **max_depth=4+**: Use only for detailed analysis

### 2. Frequency Matters

Record wrong answers consistently to build meaningful patterns:
```python
# After every quiz/test question
if not is_correct:
    record_wrong_answer(user_id, concept_name)
```

### 3. Combine with Importance Scores

```python
# Focus on high-impact concepts
critical_concepts = [
    c for c in review_path
    if c['importance'] > 100 and c['wrong_count'] > 1
]
```

### 4. Track Progress

```python
# Re-test concepts after review
if retested_correctly:
    # Concept mastered - update tracking
    mark_concept_mastered(user_id, concept_name)
```

## Integration Example

### Quiz Application Integration

```python
class QuizHandler:
    def __init__(self, api_url):
        self.api_url = api_url
    
    def handle_answer(self, user_id, question):
        answer = get_user_answer()
        
        if not self.check_answer(answer, question):
            # Wrong answer - analyze cluster
            analysis = self.analyze_wrong(
                user_id,
                question.concept_name
            )
            
            # Show knowledge gap
            self.display_gap_analysis(analysis)
            
            # Recommend review
            self.create_review_session(
                analysis['suggested_review_path']
            )
            
            return False
        
        return True
    
    def analyze_wrong(self, user_id, concept_name):
        response = requests.post(
            f"{self.api_url}/wrong-answer/analyze",
            json={
                "user_id": user_id,
                "concept_name": concept_name,
                "max_depth": 2
            }
        )
        return response.json()
```

## Performance Considerations

- **Path finding** is O(n*m) where n=nodes, m=max_depth
- **Caching**: Results are not cached - implement caching if needed
- **Batch operations**: Use transaction batching for multiple recordings
- **Indexing**: Ensure indexes exist on:
  - `WrongAnswer.user_id`
  - `WrongAnswer.concept_name`
  - `Concept.name`

## Future Enhancements

- [ ] Weight paths by concept difficulty
- [ ] Time-decay for old wrong answers
- [ ] Clustering algorithm for concept groups
- [ ] Predictive analytics for likely future mistakes
- [ ] Multi-user pattern detection
- [ ] Automated difficulty adjustment

---

**See also:**
- [API Documentation](API_README.md)
- [Graph Manager Documentation](ARCHITECTURE.md)
- [Demo Script](../scripts/demo_wrong_answer_analysis.py)
