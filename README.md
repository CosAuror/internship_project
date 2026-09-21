# Модуль «Граф товаров и RAG-поиск»

Полнофункциональная система товарного графа и гибридных RAG-рекомендаций для e-commerce и складских систем.

## 🚀 Возможности
- **Neo4j 5.x Модель каталога**:
  - Иерархия категорий (`PARENT_OF`), бренды (`MADE_BY`), поставщики (`SUPPLIES`), история покупок (`PURCHASED`).
  - Реифицированная связь `(Product)-[:HAS_RELATED]->(RelatedProduct)-[:REFERS_TO]->(Product)` с метриками `confidence`, `lift`, `support`, `relation_type`.
  - Связи взаимозаменяемости `(Product)-[:ANALOG_OF]->(Product)` для товаров не в наличии.
- **RAG-модуль**:
  - **Гибридный retrieval**: обход графа + анализ co-purchase паттернов + векторный поиск по Neo4j Vector Index (`db.index.vector.queryNodes`) со слиянием через Reciprocal Rank Fusion (RRF).
  - **Ранжирование и персонализация**: учет ценового сегмента покупателя, наличия на складе, аффинитивности к брендам.
  - **Поиск аналогов**: подбор заменителей для товаров с `stock_qty = 0` (в наличии либо «под заказ» с указанием поставщика и `lead_time_days`).
  - **Генерация объяснений**: LLM-генерация с встроенной защитой от prompt injection (изолированная передача структурированных данных).
- **Интерактивная визуализация**:
  - React + TypeScript на базе `react-force-graph-2d`.
  - Цветовая дифференциация по типам узлов, индикация остатков, тултипы, hover-подсветка соседей, ленивый expand по двойному клику.
  - Фильтры по типам узлов, наличию, глубине обхода и полнотекстовый поиск.

---

## 🛠️ Стек технологий
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, neo4j driver, OpenAI API / Mock Provider.
- **База данных**: Neo4j 5.x Community / AuraDB.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, react-force-graph-2d.
- **Тестирование**: pytest, pytest-asyncio, pytest-cov, vitest, testing-library.

---

## 📦 Быстрый старт

### Вариант 1: Запуск через Docker Compose (Рекомендуемый)
```bash
# 1. Клонировать репозиторий и скопировать .env
cp .env.example .env

# 2. Поднять сервисы Neo4j, Backend и Frontend
docker-compose up -d neo4j backend frontend

# 3. Применить миграции
docker-compose run --rm migrations

# 4. Заполнить базу реалистичными seed-данными (≥200 товаров, ≥50 клиентов)
docker-compose run --rm seed
```
- **Frontend UI**: http://localhost:3000
- **FastAPI Swagger Docs**: http://localhost:8000/docs
- **Neo4j Browser**: http://localhost:7474 (логин/пароль по умолчанию: `neo4j / changeme123`)

---

### Вариант 2: Локальный запуск Backend

```bash
# Установка зависимостей
pip install -r backend/requirements-dev.txt

# Запуск тестов
pytest backend/tests/ -v

# Запуск backend сервера
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🧪 Запуск тестов
```bash
# Unit и Integration тесты Backend (с Mock Neo4j)
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# Линтер
ruff check backend/
```
