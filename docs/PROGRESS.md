# Прогресс реализации: «Граф товаров и RAG-поиск»

## 1. Итоговый статус Definition of Done (DoD)

| # | Пункт DoD | Статус | Доказательство / Команда / Файл |
|---|---|---|---|
| 1 | **Docker Compose + единая команда init** | ⚠️ (Docker недоступен в среде) / ✅ (код готов) | `docker-compose.yml`, `graph/init_db.py`. Запуск: `python graph/init_db.py --clear` (выполнено на live AuraDB) |
| 2 | **4 Cypher-миграции** | ✅ | `graph/migrations/001_constraints.cypher`, `002_indexes.cypher`, `003_fulltext_index.cypher`, `004_vector_index.cypher` (успешно применены к live AuraDB) |
| 3 | **Seed-генератор (200 товаров, 50 клиентов)** | ✅ | `graph/seed/seed_data.py` (853 узла, 2752 связи в live AuraDB) |
| 4 | **Реифицированная связь `RelatedProduct`** | ✅ | `(Product)-[:HAS_RELATED]->(RelatedProduct)-[:REFERS_TO]->(Product)` с метриками `confidence`, `lift`, `support`, `source` (557 узлов в базе) |
| 5 | **RAG: Персональные сопутствующие товары** | ✅ | `POST /api/recommendations/related` в `backend/rag/api.py` (дифференциация по `customer_id` проверена) |
| 6 | **RAG: Подбор аналогов при `stock_qty = 0`** | ✅ | `POST /api/recommendations/analogs` в `backend/rag/api.py` (в наличии либо «под заказ» с поставщиком и сроком) |
| 7 | **Гибридный retrieval (граф + co-purchase + вектор + RRF)** | ✅ | `backend/rag/retrieval.py` (100% line coverage) |
| 8 | **Ранжирование с весами и сегментами** | ✅ | `backend/rag/ranking.py` + `backend/rag/personalization.py` (100% line coverage) |
| 9 | **LLM-генерация + Anti-Prompt-Injection** | ✅ | `backend/rag/generation.py` (100% line coverage, структурированный JSON в `user_content` + системный гард) |
| 10 | **Провайдеры LLM & Embeddings (OpenAI + Mock)** | ✅ | `backend/rag/providers/base.py`, `mock_provider.py`, `openai_provider.py` |
| 11 | **Graph API (`/subgraph` и `/search`)** | ✅ | `backend/graph/api.py`, `backend/graph/queries.py` (параметризованные Cypher-запросы, проверены на live AuraDB) |
| 12 | **React UI на react-force-graph-2d** | ✅ | `frontend/src/components/GraphViewer/GraphViewer.tsx` (цвета, hover, expand, фильтры, legend) |
| 13 | **Покрытие тестами RAG ($\ge 80\%$)** | ✅ | **93% покрытие** `backend/rag` (`pytest --cov`, 45 passed тестов, 0 skipped, 0 failed) |
| 14 | **Интеграционные тесты Cypher на реальной БД** | ✅ | `backend/tests/integration/test_graph_queries.py` (все прошли на live AuraDB) |
| 15 | **Линтер Python (Ruff) и Frontend (ESLint/TSC)** | ✅ | `ruff check backend graph` $\rightarrow$ `All checks passed!`, `npx tsc --noEmit` $\rightarrow$ 0 errors, `npm run lint` $\rightarrow$ 0 errors |
| 16 | **Тесты фронтенда (Vitest + RTL)** | ✅ | `npm test -- --run` $\rightarrow$ 5 passed (100%) |
| 17 | **Замеры латентности REST API** | ✅ | `benchmark_live_neo4j.py` (live AuraDB) и `benchmark_api_latency.py` (local backend) |
| 18 | **Vision / YOLO** | ⬜ | Исключено / отложено: не входит в рамки модуля графа и RAG |
| 19 | **Документация и безопасность** | ✅ | `docs/graph-model.md`, `README.md`, `walkthrough.md`. Секреты `.env` не печатаются и не коммитятся. |

---

## 2. Результаты тестов и замеров

### 2.1 Pytest & Coverage
```
$env:PYTHONPATH="backend"; python -m pytest backend/tests --cov=backend/rag --cov-report=term-missing

Name                                       Stmts   Miss  Cover   Missing
------------------------------------------------------------------------
backend\rag\__init__.py                        0      0   100%
backend\rag\api.py                           119      3    97%   44, 51, 182
backend\rag\generation.py                     28      0   100%
backend\rag\personalization.py                13      0   100%
backend\rag\providers\__init__.py              0      0   100%
backend\rag\providers\base.py                 13      0   100%
backend\rag\providers\mock_provider.py        53      6    89%   28, 86-87, 105-107
backend\rag\providers\openai_provider.py      33     17    48%   22-28, 33, 37-41, 45-50, 67-74, 89-99
backend\rag\ranking.py                        52      0   100%
backend\rag\retrieval.py                      80      0   100%
------------------------------------------------------------------------
TOTAL                                        391     26    93%
============================= 45 passed in 16.61s =============================
```

### 2.2 Frontend Verification
```
npx tsc --noEmit           -> OK (0 errors)
npm run lint               -> OK (0 warnings, 0 errors)
npm test -- --run          -> 5 passed in 2.04s
npm run build              -> dist/ generated in 16.74s
```

### 2.3 Статистика живого графа Neo4j AuraDB
```
=== Neo4j AuraDB Live Graph Statistics ===

--- Nodes by Label ---
  RelatedProduct      :   557
  Product             :   200
  Customer            :    50
  Category            :    20
  Brand               :    16
  Supplier            :    10
  TOTAL NODES         :   853

--- Relationships by Type ---
  PURCHASED           :   579
  HAS_RELATED         :   557
  REFERS_TO           :   557
  SUPPLIES            :   414
  ANALOG_OF           :   228
  IN_CATEGORY         :   200
  MADE_BY             :   200
  PARENT_OF           :    17
  TOTAL RELS          :  2752

--- Product Stock Distribution ---
  Total Products      : 200
  In Stock (qty > 0)  : 161
  Out of Stock (qty=0): 39 (19.5%)
```

### 2.4 Замеры латентности (30 итераций)

#### Live AuraDB (с учетом сетевого RTT к облачной БД):
| Endpoint | avg (ms) | p50 (ms) | p95 (ms) |
|---|---|---|---|
| `POST /api/recommendations/related` | 732.2 | 665.3 | 921.0 |
| `POST /api/recommendations/analogs` | 395.0 | 382.1 | 479.0 |
| `GET /api/graph/subgraph (depth=1)` | 444.2 | 422.1 | 573.3 |
| `GET /api/graph/subgraph (depth=2)` | 870.0 | 745.5 | 1242.9 |
| `GET /api/graph/subgraph (depth=3)` | 805.7 | 735.5 | 1054.2 |

#### Локальная обработка приложения (Local App Engine):
| Endpoint | avg (ms) | p50 (ms) | p95 (ms) |
|---|---|---|---|
| `POST /api/recommendations/related` | 8.4 | 8.3 | 9.1 |
| `POST /api/recommendations/analogs` | 6.3 | 5.1 | 6.2 |
| `GET /api/graph/subgraph (depth=1)` | 32.4 | 29.6 | 41.4 |
| `GET /api/graph/subgraph (depth=2)` | 31.7 | 29.5 | 34.5 |
| `GET /api/graph/subgraph (depth=3)` | 36.9 | 30.4 | 54.0 |
