# Модель графа Neo4j: «Товарный каталог и связи»

## 1. Концептуальная диаграмма (Mermaid)

```mermaid
classDiagram
    class Category {
        string id PK
        string name
        string description
        int level
    }

    class Product {
        string sku PK
        string name
        string description
        float price
        string currency
        int stock_qty
        string attributes "JSON-map"
        list~float~ embedding "1536 dim vector"
        datetime updated_at
    }

    class Brand {
        string id PK
        string name
        string country
    }

    class Supplier {
        string id PK
        string name
        string country
        float rating
        int lead_time_days
    }

    class RelatedProduct {
        string id PK
        string relation_type "accessory|consumable|bundle|upsell"
        float confidence "0.0..1.0"
        float support
        float lift
        string source "manual|co_purchase|llm"
    }

    class Customer {
        string id PK
        string segment "budget|standard|premium|b2b"
    }

    Category "1" --> "*" Category : PARENT_OF
    Product "*" --> "1" Category : IN_CATEGORY
    Product "*" --> "1" Brand : MADE_BY
    Supplier "*" --> "*" Product : SUPPLIES {price, lead_time_days, available_qty}
    Product "1" --> "*" RelatedProduct : HAS_RELATED
    RelatedProduct "*" --> "1" Product : REFERS_TO
    Product "*" --> "*" Product : ANALOG_OF {similarity, reason}
    Customer "*" --> "*" Product : PURCHASED {qty, ts}
```

---

## 2. Обоснование реифицированной связи `RelatedProduct`

Вместо прямой бинарной связи `(Product)-[:RELATED]->(Product)` используется реифицированный промежуточный узел:
`(Product)-[:HAS_RELATED]->(RelatedProduct)-[:REFERS_TO]->(Product)`

### Плюсы (Benefits):
1. **Богатая атрибутика**: Узел `RelatedProduct` может хранить множество метрик (`confidence`, `support`, `lift`, `relation_type`, `source`, `updated_at`, `experiment_id`) без перегрузки ребер графа.
2. **Индексируемость**: По свойствам узла `RelatedProduct` (например `confidence`, `relation_type`, `source`) строятся B-Tree/Range индексы для сверхбыстрой фильтрации кандидатов в RAG-пайплайне.
3. **Версионирование и происхождение данных**: Можно разделять связи, сгенерированные LLM, правилами ассоциаций (co-purchase) или заведенные контент-менеджерами вручную.

### Компромиссы (Trade-offs) и оптимизация:
1. **Длина пути (2 hops вместо 1)**: Запрос требует прохода через промежуточный узел. В Cypher это решается эффективным паттерном:
   `MATCH (p:Product {sku: $sku})-[:HAS_RELATED]->(rp:RelatedProduct)-[:REFERS_TO]->(target:Product)`
2. **Объем графа**: Количество узлов увеличивается. Для оптимизации добавлены составные индексы и ограничения уникальности.

---

## 3. Примеры ключевых Cypher-запросов

### 3.1. Получение сопутствующих товаров по графу
```cypher
MATCH (source:Product)-[:HAS_RELATED]->(rp:RelatedProduct)-[:REFERS_TO]->(target:Product)
WHERE source.sku IN $skus AND NOT target.sku IN $skus
OPTIONAL MATCH (target)-[:IN_CATEGORY]->(cat:Category)
OPTIONAL MATCH (target)-[:MADE_BY]->(brand:Brand)
RETURN DISTINCT
    target.sku AS sku,
    target.name AS name,
    target.price AS price,
    target.stock_qty AS stock_qty,
    target.description AS description,
    target.attributes AS attributes,
    cat.id AS category_id,
    brand.id AS brand_id,
    max(rp.confidence) AS confidence,
    max(rp.lift) AS lift,
    rp.relation_type AS relation_type
ORDER BY confidence DESC
LIMIT $limit;
```

### 3.2. Поиск аналогов при отсутствии товара на складе (`stock_qty = 0`)
```cypher
MATCH (source:Product {sku: $sku})-[ao:ANALOG_OF]->(analog:Product)
WHERE analog.price >= $price_min AND analog.price <= $price_max
OPTIONAL MATCH (analog)-[:IN_CATEGORY]->(cat:Category)
OPTIONAL MATCH (analog)-[:MADE_BY]->(brand:Brand)
RETURN DISTINCT
    analog.sku AS sku,
    analog.name AS name,
    analog.price AS price,
    analog.stock_qty AS stock_qty,
    analog.description AS description,
    analog.attributes AS attributes,
    cat.id AS category_id,
    brand.id AS brand_id,
    coalesce(ao.similarity, 0.8) AS similarity,
    'analog_of' AS retrieval_source
ORDER BY analog.stock_qty DESC, similarity DESC
LIMIT $limit;
```

### 3.3. Векторный поиск по эмбеддингам (`Product.embedding`)
```cypher
CALL db.index.vector.queryNodes('product_embedding_idx', $limit_padded, $embedding)
YIELD node AS target, score
WHERE NOT target.sku IN $exclude_skus AND target.embedding IS NOT NULL
OPTIONAL MATCH (target)-[:IN_CATEGORY]->(cat:Category)
OPTIONAL MATCH (target)-[:MADE_BY]->(brand:Brand)
RETURN
    target.sku AS sku,
    target.name AS name,
    target.price AS price,
    target.stock_qty AS stock_qty,
    target.description AS description,
    target.attributes AS attributes,
    cat.id AS category_id,
    brand.id AS brand_id,
    score AS confidence
ORDER BY score DESC
LIMIT $limit;
```

### 3.4. Получение подграфа для визуализации (1–3 шага)
```cypher
MATCH path = (center)-[*1..$depth]-(neighbor)
WHERE (center:Product {sku: $center} OR center.id = $center)
  AND NOT neighbor:Customer
WITH center, relationships(path) AS rels, nodes(path) AS path_nodes
UNWIND path_nodes AS n
WITH DISTINCT n
RETURN n
LIMIT $limit;
```
