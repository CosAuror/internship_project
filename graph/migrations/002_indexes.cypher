// Migration 002: Performance indexes
// Idempotent: uses CREATE INDEX IF NOT EXISTS

// Product indexes
CREATE INDEX product_name_idx IF NOT EXISTS
FOR (p:Product) ON (p.name);

CREATE INDEX product_stock_idx IF NOT EXISTS
FOR (p:Product) ON (p.stock_qty);

CREATE INDEX product_price_idx IF NOT EXISTS
FOR (p:Product) ON (p.price);

CREATE INDEX product_updated_at_idx IF NOT EXISTS
FOR (p:Product) ON (p.updated_at);

// Category indexes
CREATE INDEX category_name_idx IF NOT EXISTS
FOR (c:Category) ON (c.name);

CREATE INDEX category_level_idx IF NOT EXISTS
FOR (c:Category) ON (c.level);

// Brand indexes
CREATE INDEX brand_name_idx IF NOT EXISTS
FOR (b:Brand) ON (b.name);

// Supplier indexes
CREATE INDEX supplier_rating_idx IF NOT EXISTS
FOR (s:Supplier) ON (s.rating);

// RelatedProduct indexes (critical for RAG ranking)
CREATE INDEX related_product_confidence_idx IF NOT EXISTS
FOR (r:RelatedProduct) ON (r.confidence);

CREATE INDEX related_product_relation_type_idx IF NOT EXISTS
FOR (r:RelatedProduct) ON (r.relation_type);

CREATE INDEX related_product_source_idx IF NOT EXISTS
FOR (r:RelatedProduct) ON (r.source);

// Customer indexes
CREATE INDEX customer_segment_idx IF NOT EXISTS
FOR (c:Customer) ON (c.segment);
