// Migration 003: Full-text indexes for search
// Idempotent: uses CREATE FULLTEXT INDEX IF NOT EXISTS

// Full-text search on Product name and description
CREATE FULLTEXT INDEX product_fulltext IF NOT EXISTS
FOR (p:Product) ON EACH [p.name, p.description];

// Full-text search on Category name and description
CREATE FULLTEXT INDEX category_fulltext IF NOT EXISTS
FOR (c:Category) ON EACH [c.name, c.description];

// Full-text search on Brand name
CREATE FULLTEXT INDEX brand_fulltext IF NOT EXISTS
FOR (b:Brand) ON EACH [b.name];

// Full-text search on Supplier name
CREATE FULLTEXT INDEX supplier_fulltext IF NOT EXISTS
FOR (s:Supplier) ON EACH [s.name];
