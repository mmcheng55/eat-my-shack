"""Neo4j graph database operations."""

from typing import Set, List, Optional
from neo4j import GraphDatabase
from models import Concept, Relationship
from merger import GraphMerger


class GraphManager:
    """Manage Neo4j graph database operations."""

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        use_llm_merge: bool = True,
        featherless_api_key: Optional[str] = None,
    ):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))
        self.merger = GraphMerger(use_llm=use_llm_merge, api_key=featherless_api_key)

    def close(self):
        """Close the database connection."""
        if self.driver:
            self.driver.close()

    def get_existing_concept(self, concept_name: str) -> dict:
        """Check if concept exists and get its data."""
        with self.driver.session() as session:
            result = session.run(
                "MATCH (c:Concept {name: $name}) "
                "RETURN c.name as name, c.importance as importance, "
                "c.definition as definition, c.sources as sources",
                name=concept_name,
            )
            record = result.single()
            return dict(record) if record else None

    def upsert_concept(self, concept: Concept, lecture_name: str):
        """Insert or update concept with importance tracking and hierarchy-based sizing."""
        with self.driver.session() as session:
            # Calculate visual size based on hierarchy (h1 largest, h6 smallest)
            # Higher level headings (h1=1) get larger size, lower headings (h6=6) get smaller
            # For non-topics (hierarchy_level=0), use medium size based on type
            if concept.hierarchy_level > 0:
                # Invert: h1 (level 1) = size 6, h6 (level 6) = size 1
                size = 7 - concept.hierarchy_level
            else:
                # Non-heading concepts get medium sizes based on type
                type_sizes = {
                    "term": 4,
                    "formula": 4,
                    "key_point": 3,
                    "example": 2,
                    "concept": 3,
                }
                size = type_sizes.get(concept.type, 3)

            session.run(
                """
                MERGE (c:Concept {name: $name})
                ON CREATE SET
                    c.definition = $definition,
                    c.type = $type,
                    c.context = $context,
                    c.importance = $importance,
                    c.sources = $sources,
                    c.hierarchy_level = $hierarchy_level,
                    c.size = $size,
                    c.created = datetime()
                ON MATCH SET
                    c.importance = c.importance + 1,
                    c.sources = c.sources + [s IN $sources WHERE NOT s IN c.sources],
                    c.hierarchy_level = $hierarchy_level,
                    c.size = $size,
                    c.definition = CASE 
                        WHEN size($definition) > size(coalesce(c.definition, ''))
                        THEN $definition 
                        ELSE coalesce(c.definition, $definition)
                    END,
                    c.updated = datetime()
                WITH c
                MATCH (l:Lecture {name: $lecture})
                MERGE (l)-[:CONTAINS]->(c)
                """,
                name=concept.name,
                definition=concept.definition,
                type=concept.type,
                context=concept.context,
                importance=concept.importance,
                sources=concept.sources,
                hierarchy_level=concept.hierarchy_level,
                size=size,
                lecture=lecture_name,
            )

    def upsert_relationship(self, rel: Relationship):
        """Insert or update relationship."""
        with self.driver.session() as session:
            session.run(
                f"""
                MATCH (source:Concept {{name: $source}})
                MATCH (target:Concept {{name: $target}})
                MERGE (source)-[r:{rel.type}]->(target)
                ON CREATE SET r.description = $description, r.created = datetime()
                ON MATCH SET r.updated = datetime()
                """,
                source=rel.source,
                target=rel.target,
                description=rel.description,
            )

    def create_lecture(self, lecture_name: str, source_url: str = ""):
        """Create or update lecture node."""
        with self.driver.session() as session:
            session.run(
                """
                MERGE (l:Lecture {name: $name})
                ON CREATE SET 
                    l.created = datetime(),
                    l.source_url = $url,
                    l.document_count = 1
                ON MATCH SET
                    l.document_count = l.document_count + 1,
                    l.updated = datetime()
                """,
                name=lecture_name,
                url=source_url,
            )

    def save_graph(
        self,
        concepts: Set[Concept],
        relationships: List[Relationship],
        lecture_name: str,
        source_url: str = "",
    ):
        """Save complete knowledge graph to Neo4j."""
        # Create lecture node
        self.create_lecture(lecture_name, source_url)

        # Upsert all concepts
        for concept in concepts:
            self.upsert_concept(concept, lecture_name)

        # Upsert all relationships
        for rel in relationships:
            self.upsert_relationship(rel)

        # Recalculate importance using PageRank-style algorithm
        self.recalculate_importance(lecture_name)

    def recalculate_importance(self, lecture_name: str):
        """
        Recalculate importance scores using PageRank-style algorithm.
        Considers:
        - Hierarchy level (h1 > h2 > ... > h6)
        - Document frequency (how many sources reference it)
        - Incoming relationships (how many concepts link to it)
        - Importance of linking concepts (weighted by their importance)
        """
        with self.driver.session() as session:
            # Step 1: Calculate base importance from hierarchy and frequency
            session.run(
                """
                MATCH (l:Lecture {name: $lecture_name})-[:CONTAINS]->(c:Concept)
                WITH c
                // Base score from hierarchy (h1=6, h6=1, non-heading=2)
                SET c.hierarchy_score = CASE 
                    WHEN c.hierarchy_level > 0 THEN (7 - c.hierarchy_level) * 2.0
                    ELSE 2.0
                END,
                // Frequency score (number of sources)
                c.frequency_score = toFloat(size(c.sources))
                """,
                lecture_name=lecture_name,
            )

            # Step 2: Run iterative PageRank-style calculation
            # Iterate 5 times to let importance propagate through the graph
            for iteration in range(5):
                session.run(
                    """
                    MATCH (l:Lecture {name: $lecture_name})-[:CONTAINS]->(c:Concept)
                    OPTIONAL MATCH (source:Concept)-[r]->(c)
                    WHERE type(r) IN ['IS_SUBTOPIC_OF', 'RELATES_TO', 'DEFINED_IN']
                    WITH c, 
                         c.hierarchy_score as hierarchy_score,
                         c.frequency_score as frequency_score,
                         collect(DISTINCT source) as incoming_nodes
                    WITH c, hierarchy_score, frequency_score, incoming_nodes,
                         // Calculate incoming importance (sum of linking nodes' importance)
                         reduce(total = 0.0, node IN incoming_nodes | 
                            total + coalesce(node.importance, 1.0) * 0.5
                         ) as incoming_importance,
                         // Count of incoming relationships
                         size(incoming_nodes) as incoming_count
                    // Final importance formula:
                    // importance = hierarchy_weight + frequency_weight + relationship_weight
                    SET c.importance = 
                        hierarchy_score * 5.0 +           // Hierarchy base (h1=60, h2=50, etc)
                        frequency_score * 3.0 +           // Frequency boost
                        incoming_importance * 2.0 +       // Incoming link importance
                        incoming_count * 2.0              // Relationship count boost
                    // Ensure minimum importance of 1
                    WITH c
                    WHERE c.importance < 1
                    SET c.importance = 1
                    """,
                    lecture_name=lecture_name,
                )

            # Step 3: Convert to integer and ensure reasonable range
            session.run(
                """
                MATCH (l:Lecture {name: $lecture_name})-[:CONTAINS]->(c:Concept)
                SET c.importance = toInteger(c.importance)
                WITH c
                WHERE c.importance < 1
                SET c.importance = 1
                """,
                lecture_name=lecture_name,
            )

    def get_concept_importance_stats(self) -> List[dict]:
        """Get concepts ordered by importance."""
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (c:Concept)
                RETURN c.name as name, c.type as type, 
                       c.importance as importance, 
                       size(c.sources) as source_count
                ORDER BY c.importance DESC
                LIMIT 20
                """
            )
            return [dict(record) for record in result]

    def get_lecture_stats(self) -> dict:
        """Get overall graph statistics."""
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (l:Lecture)
                WITH count(l) as lecture_count
                MATCH (c:Concept)
                WITH lecture_count, count(c) as concept_count, 
                     avg(coalesce(c.importance, 1)) as avg_importance
                MATCH ()-[r]->()
                RETURN lecture_count, concept_count, 
                       count(r) as relationship_count,
                       avg_importance
                """
            )
            record = result.single()
            return dict(record) if record else {}

    def get_user_graph(self, user_id: str) -> dict:
        """Get all concepts and relationships for a specific user."""
        with self.driver.session() as session:
            # Get all concepts for this user
            concepts_result = session.run(
                """
                MATCH (l:Lecture {name: $user_id})-[:CONTAINS]->(c:Concept)
                OPTIONAL MATCH (c)<-[w:WRONG_ANSWER]-()
                RETURN c.name as name, 
                       c.definition as definition,
                       c.type as type,
                       c.context as context,
                       c.importance as importance,
                       c.sources as sources,
                       coalesce(c.hierarchy_level, 0) as hierarchy_level,
                       coalesce(c.size, 3) as size,
                       coalesce(w.count, 0) as wrong_count,
                       toString(c.created) as created,
                       toString(c.updated) as updated
                ORDER BY c.hierarchy_level ASC, c.importance DESC
                """,
                user_id=user_id,
            )
            concepts = [dict(record) for record in concepts_result]

            # Get all relationships for this user's concepts
            relationships_result = session.run(
                """
                MATCH (l:Lecture {name: $user_id})-[:CONTAINS]->(c1:Concept)
                MATCH (c1)-[r]->(c2:Concept)
                WHERE type(r) IN ['CONTAINS', 'RELATED_TO', 'EXAMPLE_OF', 'DEFINED_IN', 'KEY_POINT_OF', 'FORMULA_FOR']
                RETURN c1.name as source,
                       c2.name as target,
                       type(r) as type,
                       coalesce(r.description, '') as description
                """,
                user_id=user_id,
            )
            relationships = [dict(record) for record in relationships_result]

            return {"concepts": concepts, "relationships": relationships}

    def get_user_stats(self, user_id: str) -> dict:
        """Get statistics for a specific user's knowledge graph."""
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (l:Lecture {name: $user_id})-[:CONTAINS]->(c:Concept)
                WITH count(c) as concept_count, 
                     avg(coalesce(c.importance, 1)) as avg_importance
                MATCH (l:Lecture {name: $user_id})-[:CONTAINS]->(c1:Concept)
                MATCH (c1)-[r]->(c2:Concept)
                RETURN concept_count, 
                       count(r) as relationship_count,
                       avg_importance
                """,
                user_id=user_id,
            )
            record = result.single()
            return (
                dict(record)
                if record
                else {"concept_count": 0, "relationship_count": 0, "avg_importance": 0}
            )

    def record_wrong_answer(self, user_id: str, concept_name: str):
        """Record that a user got a question wrong for a specific concept."""
        with self.driver.session() as session:
            session.run(
                """
                MATCH (c:Concept {name: $concept_name})
                MERGE (w:WrongAnswer {user_id: $user_id, concept_name: $concept_name})
                ON CREATE SET 
                    w.count = 1,
                    w.first_wrong = datetime(),
                    w.last_wrong = datetime()
                ON MATCH SET 
                    w.count = w.count + 1,
                    w.last_wrong = datetime()
                MERGE (c)-[:HAS_WRONG_ANSWER]->(w)
                """,
                user_id=user_id,
                concept_name=concept_name,
            )

    def find_connected_wrong_nodes(
        self, user_id: str, recent_wrong_concept: str, max_depth: int = 3
    ) -> dict:
        """Find cluster of nodes connected to recent wrong node and other previously wrong nodes.

        Args:
            user_id: User identifier
            recent_wrong_concept: The concept name that was recently answered incorrectly
            max_depth: Maximum depth to search for connections (default: 3)

        Returns:
            dict with:
                - recent_node: The recently wrong concept
                - connected_wrong_nodes: List of previously wrong concepts connected to recent one
                - suggested_review_path: Ordered list of concepts to review
                - cluster_stats: Statistics about the problematic cluster
        """
        with self.driver.session() as session:
            # First, record this wrong answer
            self.record_wrong_answer(user_id, recent_wrong_concept)

            # Find all previously wrong concepts for this user
            previous_wrong = session.run(
                """
                MATCH (w:WrongAnswer {user_id: $user_id})
                WHERE w.concept_name <> $recent_concept
                RETURN w.concept_name as name, 
                       w.count as wrong_count,
                       w.last_wrong as last_wrong
                ORDER BY w.count DESC, w.last_wrong DESC
                """,
                user_id=user_id,
                recent_concept=recent_wrong_concept,
            )
            previous_wrong_nodes = [dict(record) for record in previous_wrong]

            # Find paths from recent wrong concept to other wrong concepts
            paths_result = session.run(
                """
                MATCH (recent:Concept {name: $recent_concept})
                MATCH (previous:Concept)
                WHERE previous.name IN $previous_names
                WITH recent, previous
                MATCH path = shortestPath((recent)-[*..%d]-(previous))
                WITH path, previous, length(path) as path_length
                ORDER BY path_length ASC
                RETURN 
                    previous.name as connected_concept,
                    path_length,
                    [node in nodes(path) | node.name] as path_nodes
                LIMIT 10
                """
                % max_depth,
                recent_concept=recent_wrong_concept,
                previous_names=[n["name"] for n in previous_wrong_nodes],
            )
            connected_paths = [dict(record) for record in paths_result]

            # Get all unique nodes in the problematic cluster
            cluster_nodes = set([recent_wrong_concept])
            for path_info in connected_paths:
                cluster_nodes.update(path_info["path_nodes"])

            # Get detailed information about cluster nodes
            cluster_details = session.run(
                """
                MATCH (c:Concept)
                WHERE c.name IN $cluster_names
                OPTIONAL MATCH (c)-[:HAS_WRONG_ANSWER]->(w:WrongAnswer {user_id: $user_id})
                RETURN c.name as name,
                       c.type as type,
                       c.definition as definition,
                       coalesce(c.importance, 0) as importance,
                       coalesce(c.hierarchy_level, 0) as hierarchy_level,
                       coalesce(w.count, 0) as wrong_count
                ORDER BY wrong_count DESC, importance DESC
                """,
                cluster_names=list(cluster_nodes),
                user_id=user_id,
            )
            cluster_node_details = [dict(record) for record in cluster_details]

            # Build suggested review path (ordered by hierarchy, then importance)
            review_path = [
                {
                    "name": node["name"],
                    "type": node["type"],
                    "wrong_count": node["wrong_count"],
                    "importance": node["importance"],
                    "hierarchy_level": node["hierarchy_level"],
                }
                for node in cluster_node_details
            ]

            # Calculate cluster statistics
            total_wrong_count = sum(
                node["wrong_count"] for node in cluster_node_details
            )
            avg_importance = (
                sum(node["importance"] for node in cluster_node_details)
                / len(cluster_node_details)
                if cluster_node_details
                else 0
            )

            return {
                "recent_node": recent_wrong_concept,
                "connected_wrong_nodes": [
                    p["connected_concept"] for p in connected_paths
                ],
                "connection_paths": connected_paths,
                "suggested_review_path": review_path,
                "cluster_stats": {
                    "total_nodes": len(cluster_node_details),
                    "nodes_with_wrong_answers": len(
                        [n for n in cluster_node_details if n["wrong_count"] > 0]
                    ),
                    "total_wrong_count": total_wrong_count,
                    "avg_importance": round(avg_importance, 2),
                    "max_path_length": (
                        max([p["path_length"] for p in connected_paths])
                        if connected_paths
                        else 0
                    ),
                },
            }
