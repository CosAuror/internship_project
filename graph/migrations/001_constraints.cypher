// Migration 001: Unique constraints
// Idempotent: uses CREATE CONSTRAINT IF NOT EXISTS

// Product SKU must be unique
CREATE CONSTRAINT product_sku_unique IF NOT EXISTS
FOR (p:Product) REQUIRE p.sku IS UNIQUE;

// Category ID must be unique
CREATE CONSTRAINT category_id_unique IF NOT EXISTS
FOR (c:Category) REQUIRE c.id IS UNIQUE;

// Brand ID must be unique
CREATE CONSTRAINT brand_id_unique IF NOT EXISTS
FOR (b:Brand) REQUIRE b.id IS UNIQUE;

// Supplier ID must be unique
CREATE CONSTRAINT supplier_id_unique IF NOT EXISTS
FOR (s:Supplier) REQUIRE s.id IS UNIQUE;

// Customer ID must be unique
CREATE CONSTRAINT customer_id_unique IF NOT EXISTS
FOR (c:Customer) REQUIRE c.id IS UNIQUE;

// RelatedProduct ID must be unique
CREATE CONSTRAINT related_product_id_unique IF NOT EXISTS
FOR (r:RelatedProduct) REQUIRE r.id IS UNIQUE;

// Product properties existence
CREATE CONSTRAINT product_sku_exists IF NOT EXISTS
FOR (p:Product) REQUIRE p.sku IS NOT NULL;

CREATE CONSTRAINT product_name_exists IF NOT EXISTS
FOR (p:Product) REQUIRE p.name IS NOT NULL;
