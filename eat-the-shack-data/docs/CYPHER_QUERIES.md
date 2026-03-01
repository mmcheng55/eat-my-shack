# Quick Cypher Query Reference

Copy and paste these queries directly into Neo4j Browser.

## 🔍 Basic Queries

### View All Concepts
```cypher
MATCH (c:Concept)
RETURN c
LIMIT 25;
```

### View All Concepts with Details
```cypher
MATCH (c:Concept)
RETURN c.name as Name, 
       c.type as Type, 
       c.importance as Importance,
       size(c.sources) as SourceCount
ORDER BY c.importance DESC
LIMIT 20;
```

### View Complete Graph Structure
```cypher
MATCH (l:Lecture)-[:CONTAINS]->(c:Concept)
RETURN l, c
LIMIT 50;
```

## 📊 Importance & Statistics

### Top Concepts by Importance
```cypher
MATCH (c:Concept)
WHERE c.importance IS NOT NULL
RETURN c.name as Concept, 
       c.importance as Importance,
       c.type as Type,
       size(c.sources) as Sources
ORDER BY c.importance DESC
LIMIT 20;
```

### Concepts Found in Multiple Documents
```cypher
MATCH (c:Concept)
WHERE size(c.sources) >= 2
RETURN c.name as Concept,
       c.importance as Importance,
       c.sources as SourceURLs,
       size(c.sources) as SourceCount
ORDER BY size(c.sources) DESC;
```

### Database Statistics
```cypher
MATCH (l:Lecture)
WITH count(l) as LectureCount
MATCH (c:Concept)
WITH LectureCount, 
     count(c) as ConceptCount,
     avg(coalesce(c.importance, 1)) as AvgImportance
MATCH ()-[r]->()
RETURN LectureCount,
       ConceptCount,
       count(DISTINCT r) as RelationshipCount,
       AvgImportance;
```

## 🔗 Relationship Queries

### View All Relationship Types
```cypher
MATCH ()-[r]->()
RETURN DISTINCT type(r) as RelationType, 
       count(r) as Count
ORDER BY Count DESC;
```

### Find Topic Hierarchy
```cypher
MATCH path = (child:Concept)-[:IS_SUBTOPIC_OF]->(parent:Concept)
RETURN path
LIMIT 50;
```

### Find All Terms Belonging to a Topic
```cypher
MATCH (term:Concept)-[:BELONGS_TO]->(topic:Concept {type: 'topic'})
RETURN topic.name as Topic,
       collect(term.name) as Terms
ORDER BY topic.name;
```

### Find Related Concepts
```cypher
MATCH (c1:Concept)-[:RELATED_TO]-(c2:Concept)
RETURN c1.name as Concept1,
       c2.name as Concept2
LIMIT 50;
```

## 🔎 Search Queries

### Find Concept by Name (Partial Match)
```cypher
MATCH (c:Concept)
WHERE toLower(c.name) CONTAINS toLower("learning")
RETURN c.name, c.definition, c.importance, c.sources
ORDER BY c.importance DESC;
```

### Find All Formulas
```cypher
MATCH (c:Concept {type: 'formula'})
RETURN c.name as Formula,
       c.definition as Definition,
       c.context as Context,
       c.importance as Importance
ORDER BY c.importance DESC;
```

### Find All Examples
```cypher
MATCH (c:Concept {type: 'example'})
RETURN c.name as Example,
       c.definition as Content,
       c.context as RelatedTopic
ORDER BY c.importance DESC;
```

## 📚 Source Tracking

### Get All Source URLs
```cypher
MATCH (c:Concept)
WHERE size(c.sources) > 0
UNWIND c.sources as source
RETURN DISTINCT source as SourceURL,
       count(c) as ConceptCount
ORDER BY ConceptCount DESC;
```

### Find Concepts from Specific Source
```cypher
MATCH (c:Concept)
WHERE "https://example.com/lecture1" IN c.sources
RETURN c.name, c.type, c.importance
ORDER BY c.importance DESC;
```

### Concepts Appearing in All Documents
```cypher
MATCH (c:Concept)
WITH c, size(c.sources) as sourceCount
MATCH (l:Lecture)
WITH c, sourceCount, count(l) as lectureCount
WHERE sourceCount = lectureCount
RETURN c.name as Concept,
       c.importance as Importance,
       c.sources as Sources;
```

## 🧹 Maintenance Queries

### Count Nodes by Type
```cypher
MATCH (c:Concept)
RETURN c.type as Type, 
       count(c) as Count,
       avg(c.importance) as AvgImportance
ORDER BY Count DESC;
```

### Find Concepts Without Sources
```cypher
MATCH (c:Concept)
WHERE c.sources IS NULL OR size(c.sources) = 0
RETURN c.name, c.type
LIMIT 20;
```

### Find Orphaned Concepts (No Relationships)
```cypher
MATCH (c:Concept)
WHERE NOT (c)-[]->() AND NOT ()-[]->(c)
RETURN c.name, c.type;
```

## 🎨 Visualization Queries

### Graph of Top 5 Topics and Their Concepts
```cypher
MATCH (topic:Concept {type: 'topic'})
WITH topic
ORDER BY topic.importance DESC
LIMIT 5
MATCH path = (topic)<-[:BELONGS_TO]-(term:Concept)
RETURN path;
```

### Complete Subgraph for a Topic
```cypher
MATCH (topic:Concept {name: "Machine Learning"})
MATCH path = (topic)-[*0..2]-(related:Concept)
RETURN path
LIMIT 100;
```

### Show Knowledge Flow (Topics → Terms → Examples)
```cypher
MATCH path = (topic:Concept {type: 'topic'})
            <-[:BELONGS_TO]-(term:Concept {type: 'term'})
            <-[:EXAMPLE_OF]-(example:Concept {type: 'example'})
RETURN path
LIMIT 20;
```

---

**Tips:**
- Add `;` at the end of queries for clarity
- Use `LIMIT` to avoid overwhelming results
- Use `WHERE c.importance IS NOT NULL` to filter out null values
- Adjust `LIMIT` values based on your data size
