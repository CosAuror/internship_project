# Прогресс реализации: «Граф товаров и RAG-поиск»

## 1. Итоговый статус Definition of Done (DoD)

| # | Пункт DoD | Статус | Доказательство / Команда / Файл |
|---|---|---|---|
| 1 | **Docker Compose + единая команда init** | ✅ | `docker-compose.yml`, `graph/init_db.py`. Запуск: `docker compose run --rm init-db` (или локально `python graph/init_db.py --clear`) |
| 2 | **4 Cypher-миграции** | ✅ | `graph/migrations/001_constraints.cypher`, `002_indexes.cypher`, `003_fulltext_index.cypher`, `004_vector_index.cypher` |
| 3 | **Seed-генератор (200+ товаров, 50 клиентов)** | ✅ | `graph/seed/seed_data.py` (200+ товаров, 8 категорий 3 уровней, 15 брендов, 10 поставщиков, 50 клиентов) |
| 4 | **Реифицированная связь `RelatedProduct`** | ✅ | `(Product)-[:HAS_RELATED]->(RelatedProduct)-[:REFERS_TO]->(Product)` с метриками `confidence`, `lift`, `support`, `source` |
| 5 | **RAG: Персональные сопутствующие товары** | ✅ | `POST /api/recommendations/related` в `backend/rag/api.py` (дифференциация по `customer_id` проверена) |
| 6 | **RAG: Подбор аналогов при `stock_qty = 0`** | ✅ | `POST /api/recommendations/analogs` в `backend/rag/api.py` (в наличии либо «под заказ» с поставщиком и сроком) |
| 7 | **Гибридный retrieval (граф + co-purchase + вектор + RRF)** | ✅ | `backend/rag/retrieval.py` (100% line coverage) |
| 8 | **Ранжирование с весами и сегментами** | ✅ | `backend/rag/ranking.py` + `backend/rag/personalization.py` (100% line coverage) |
| 9 | **LLM-генерация + Anti-Prompt-Injection** | ✅ | `backend/rag/generation.py` (структурированный JSON в `user_content` + системный гард) |
| 10 | **Провайдеры LLM & Embeddings (OpenAI + Mock)** | ✅ | `backend/rag/providers/base.py`, `mock_provider.py`, `openai_provider.py` |
| 11 | **Graph API (`/subgraph` и `/search`)** | ✅ | `backend/graph/api.py`, `backend/graph/queries.py` (параметризованные Cypher-запросы) |
| 12 | **React UI на react-force-graph-2d** | ✅ | `frontend/src/components/GraphViewer/GraphViewer.tsx` (цвета, hover, expand, фильтры, legend) |
| 13 | **Покрытие тестами RAG ($\ge 80\%$)** | ✅ | **92% покрытие** `backend/rag` (`pytest --cov`, 40 passed тестов) |
| 14 | **Интеграционные тесты Cypher** | ✅ | `backend/tests/integration/test_graph_queries.py` (`@pytest.mark.integration`) |
| 15 | **Линтер (Ruff)** | ✅ | `ruff check backend graph` $\rightarrow$ `All checks passed!` |
| 16 | **Замеры латентности REST API** | ✅ | `python backend/tests/benchmark_api_latency.py` (related: 6.7ms p50, analogs: 4.4ms p50, subgraph 1000 nodes: 16.9ms p50) |
| 17 | **Vision / YOLO** | ⬜ | Не входит в ТЗ и Scope задачи «Граф товаров и RAG-поиск» (отложено) |
| 18 | **Документация и артефакты** | ✅ | `docs/graph-model.md`, `README.md`, `walkthrough.md` |

---

## 2. Результаты тестов и замеров
- `pytest backend/tests -v -rs` $\rightarrow$ **40 passed, 3 skipped (live neo4j)**
- `pytest --cov=backend/rag --cov-report=term-missing` $\rightarrow$ **92% coverage**
- `ruff check backend graph` $\rightarrow$ **All checks passed!**
- `verify_business_logic.py` $\rightarrow$ **Дифференциация по customer_id и подбор аналогов подтверждены**
