# Hierarchy-Based Node Visualization Queries

## View Concepts by Hierarchy Level

### Show all concepts with their sizes
```cypher
MATCH (c:Concept)
RETURN c.name, c.hierarchy_level, c.size, c.type, c.importance
ORDER BY c.hierarchy_level ASC, c.importance DESC;
```

### Show hierarchy structure (top-level topics)
```cypher
MATCH (c:Concept)
WHERE c.hierarchy_level = 1
RETURN c.name as Topic, c.size as Size, c.importance as Importance
ORDER BY c.name;
```

### Show full hierarchy tree
```cypher
MATCH (c:Concept)
WHERE c.hierarchy_level > 0
WITH c
ORDER BY c.hierarchy_level, c.name
RETURN c.hierarchy_level as Level,
       c.name as Name,
       c.size as Size,
       c.importance as Importance;
```

### Visualize hierarchy relationships
```cypher
MATCH (parent:Concept)-[r:IS_SUBTOPIC_OF]->(child:Concept)
RETURN parent, r, child;
```

## Size Distribution

### Count nodes by size
```cypher
MATCH (c:Concept)
RETURN c.size as NodeSize, count(*) as Count
ORDER BY NodeSize DESC;
```

### Show large nodes (h1, h2)
```cypher
MATCH (c:Concept)
WHERE c.size >= 5
RETURN c.name, c.hierarchy_level, c.size, c.type
ORDER BY c.size DESC;
```

### Show medium nodes (h3, h4, important terms)
```cypher
MATCH (c:Concept)
WHERE c.size >= 3 AND c.size < 5
RETURN c.name, c.hierarchy_level, c.size, c.type
ORDER BY c.size DESC;
```

### Show small nodes (h5, h6, examples)
```cypher
MATCH (c:Concept)
WHERE c.size < 3
RETURN c.name, c.hierarchy_level, c.size, c.type
ORDER BY c.size DESC;
```

## User-Specific Hierarchy

### Show user's knowledge graph with hierarchy
```cypher
MATCH (l:Lecture {name: $user_id})-[:CONTAINS]->(c:Concept)
RETURN c.name, 
       c.hierarchy_level,
       c.size,
       c.type,
       c.importance
ORDER BY c.hierarchy_level ASC, c.importance DESC;
```

### Show user's top-level topics only
```cypher
MATCH (l:Lecture {name: $user_id})-[:CONTAINS]->(c:Concept)
WHERE c.hierarchy_level IN [1, 2]
RETURN c.name as Topic, 
       c.hierarchy_level as Level,
       c.size as Size,
       c.importance as Importance
ORDER BY c.hierarchy_level, c.importance DESC;
```

## Visualization Tips

### Neo4j Browser: Customize node sizes
In Neo4j Browser, use this style to make nodes appear with different sizes:

```css
node {
  diameter: 50px;
}

node.Concept {
  diameter: calc(property('size') * 10px);
  caption: property('name');
  color: #4C8EDA;
}

/* Color by hierarchy level */
node.Concept[hierarchy_level=1] {
  color: #FF6B6B;  /* Red for H1 */
  diameter: 60px;
}

node.Concept[hierarchy_level=2] {
  color: #FFA07A;  /* Orange for H2 */
  diameter: 50px;
}

node.Concept[hierarchy_level=3] {
  color: #FFD93D;  /* Yellow for H3 */
  diameter: 40px;
}

node.Concept[hierarchy_level=4] {
  color: #6BCB77;  /* Green for H4 */
  diameter: 35px;
}

node.Concept[hierarchy_level=5] {
  color: #4D96FF;  /* Blue for H5 */
  diameter: 30px;
}

node.Concept[hierarchy_level=6] {
  color: #9D84B7;  /* Purple for H6 */
  diameter: 25px;
}

node.Concept[hierarchy_level=0] {
  color: #95E1D3;  /* Teal for non-headings */
  diameter: calc(property('size') * 8px);
}
```

## Example Queries for the Sample Data

### Show the course structure
```cypher
MATCH path = (h1:Concept {hierarchy_level: 1})<-[:IS_SUBTOPIC_OF*]-(child:Concept)
WHERE h1.name CONTAINS 'AMA3602'
RETURN path
LIMIT 50;
```

### Show distribution topics and their children
```cypher
MATCH (h2:Concept {hierarchy_level: 2})
WHERE h2.name = '有用分布'
OPTIONAL MATCH (h2)<-[:IS_SUBTOPIC_OF]-(h3:Concept {hierarchy_level: 3})
OPTIONAL MATCH (h3)<-[:IS_SUBTOPIC_OF]-(h4:Concept {hierarchy_level: 4})
RETURN h2.name as Topic, 
       collect(DISTINCT h3.name) as Subtopics,
       collect(DISTINCT h4.name) as Details;
```

### Find deepest hierarchy paths
```cypher
MATCH path = (leaf:Concept)-[:IS_SUBTOPIC_OF*]->(root:Concept {hierarchy_level: 1})
WHERE NOT (leaf)<-[:IS_SUBTOPIC_OF]-()
WITH path, length(path) as depth
ORDER BY depth DESC
LIMIT 10
RETURN [node in nodes(path) | node.name] as HierarchyPath, depth;
```

## Size Legend

| Size | Hierarchy Level | Description | Example |
|------|----------------|-------------|---------|
| 6 | h1 | Main course/document title | "AMA3602 APPLIED LINEAR MODELS" |
| 5 | h2 | Major sections | "有用分布", "假设检验基础" |
| 4 | h3 | Subsections / Important terms | "正态分布", "卡方分布" |
| 3 | h4 | Sub-subsections / Key points | "定义与记号", "基本性质" |
| 2 | h5 | Minor sections / Examples | Details, examples |
| 1 | h6 | Smallest sections | Fine details |
| 4 | - | Terms (non-heading) | Important definitions |
| 3 | - | Concepts (non-heading) | General concepts |
| 2 | - | Examples (non-heading) | Example content |

## API Response Example

When you query the API, concepts will include:

```json
{
  "name": "有用分布",
  "hierarchy_level": 2,
  "size": 5,
  "type": "topic",
  "importance": 3
}
```

This allows your frontend to:
- Render larger circles for h1/h2 topics
- Render medium circles for h3/h4 subtopics  
- Render small circles for h5/h6 details and examples
- Color-code by hierarchy level
- Group by hierarchy in a tree view
