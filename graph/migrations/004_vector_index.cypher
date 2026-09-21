// Migration 004: Vector index for semantic search
// Requires Neo4j 5.x with vector index support
// Idempotent: uses CREATE VECTOR INDEX IF NOT EXISTS

// Vector index on Product embeddings for semantic similarity search
CREATE VECTOR INDEX product_embedding_idx IF NOT EXISTS
FOR (p:Product) ON (p.embedding)
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 1536,
    `vector.similarity_function`: 'cosine'
  }
};
