"""Seed script: generates realistic product catalog data in Neo4j.

Generates:
- 8+ categories (3 levels of hierarchy)
- 200+ products with attributes, prices, stock levels
- 15+ brands
- 10+ suppliers with lead times and ratings
- RelatedProduct reified relationships (accessory, consumable, bundle, upsell)
- ANALOG_OF relationships between similar products
- 50+ customers with purchase history

Usage:
    python graph/seed/seed_data.py [--products N] [--customers N] [--clear]
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import random
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# Add project root to path so we can import neo4j
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

from neo4j import GraphDatabase  # noqa: E402

try:
    from faker import Faker
except ImportError:
    print("ERROR: faker not installed. Run: pip install faker")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)
fake = Faker("ru_RU")
random.seed(42)

# ---------------------------------------------------------------------------
# Data definitions
# ---------------------------------------------------------------------------

CATEGORY_TREE: list[dict[str, Any]] = [
    {
        "id": "cat-electronics",
        "name": "Электроника",
        "description": "Электронные устройства и аксессуары",
        "level": 1,
        "children": [
            {
                "id": "cat-smartphones",
                "name": "Смартфоны",
                "description": "Мобильные телефоны и смартфоны",
                "level": 2,
                "children": [
                    {"id": "cat-android", "name": "Android-смартфоны", "description": "", "level": 3, "children": []},
                    {"id": "cat-ios", "name": "iPhone", "description": "", "level": 3, "children": []},
                ],
            },
            {
                "id": "cat-laptops",
                "name": "Ноутбуки",
                "description": "Портативные компьютеры",
                "level": 2,
                "children": [
                    {"id": "cat-gaming-laptops", "name": "Игровые ноутбуки", "description": "", "level": 3, "children": []},
                    {"id": "cat-business-laptops", "name": "Бизнес-ноутбуки", "description": "", "level": 3, "children": []},
                ],
            },
            {
                "id": "cat-accessories",
                "name": "Аксессуары для техники",
                "description": "Чехлы, кабели, зарядки",
                "level": 2,
                "children": [
                    {"id": "cat-cases", "name": "Чехлы и защитные стёкла", "description": "", "level": 3, "children": []},
                    {"id": "cat-cables", "name": "Кабели и зарядные устройства", "description": "", "level": 3, "children": []},
                ],
            },
        ],
    },
    {
        "id": "cat-audio",
        "name": "Аудиотехника",
        "description": "Наушники, колонки, аудиоаппаратура",
        "level": 1,
        "children": [
            {
                "id": "cat-headphones",
                "name": "Наушники",
                "description": "Проводные и беспроводные наушники",
                "level": 2,
                "children": [
                    {"id": "cat-wireless-headphones", "name": "Беспроводные наушники", "description": "", "level": 3, "children": []},
                    {"id": "cat-wired-headphones", "name": "Проводные наушники", "description": "", "level": 3, "children": []},
                ],
            },
            {
                "id": "cat-speakers",
                "name": "Колонки",
                "description": "Портативные и стационарные колонки",
                "level": 2,
                "children": [
                    {"id": "cat-bluetooth-speakers", "name": "Bluetooth-колонки", "description": "", "level": 3, "children": []},
                ],
            },
        ],
    },
    {
        "id": "cat-photo",
        "name": "Фото и видео",
        "description": "Фотоаппараты, видеокамеры, объективы",
        "level": 1,
        "children": [
            {
                "id": "cat-cameras",
                "name": "Фотоаппараты",
                "description": "Зеркальные и беззеркальные камеры",
                "level": 2,
                "children": [
                    {"id": "cat-mirrorless", "name": "Беззеркальные камеры", "description": "", "level": 3, "children": []},
                    {"id": "cat-dslr", "name": "Зеркальные камеры", "description": "", "level": 3, "children": []},
                ],
            },
        ],
    },
]

BRANDS: list[dict[str, str]] = [
    {"id": "brand-samsung", "name": "Samsung", "country": "Южная Корея"},
    {"id": "brand-apple", "name": "Apple", "country": "США"},
    {"id": "brand-xiaomi", "name": "Xiaomi", "country": "Китай"},
    {"id": "brand-sony", "name": "Sony", "country": "Япония"},
    {"id": "brand-lg", "name": "LG", "country": "Южная Корея"},
    {"id": "brand-huawei", "name": "Huawei", "country": "Китай"},
    {"id": "brand-bose", "name": "Bose", "country": "США"},
    {"id": "brand-jbl", "name": "JBL", "country": "США"},
    {"id": "brand-asus", "name": "ASUS", "country": "Тайвань"},
    {"id": "brand-lenovo", "name": "Lenovo", "country": "Китай"},
    {"id": "brand-hp", "name": "HP", "country": "США"},
    {"id": "brand-dell", "name": "Dell", "country": "США"},
    {"id": "brand-canon", "name": "Canon", "country": "Япония"},
    {"id": "brand-nikon", "name": "Nikon", "country": "Япония"},
    {"id": "brand-anker", "name": "Anker", "country": "Китай"},
    {"id": "brand-ugreen", "name": "UGREEN", "country": "Китай"},
]

SUPPLIERS: list[dict[str, Any]] = [
    {"id": "sup-techmaster", "name": "ТехМастер ООО", "country": "Россия", "rating": 4.8, "lead_time_days": 3},
    {"id": "sup-globaltech", "name": "GlobalTech Ltd", "country": "Китай", "rating": 4.5, "lead_time_days": 14},
    {"id": "sup-eurostore", "name": "EuroStore GmbH", "country": "Германия", "rating": 4.9, "lead_time_days": 7},
    {"id": "sup-asialink", "name": "AsiaLink Co.", "country": "Гонконг", "rating": 4.2, "lead_time_days": 21},
    {"id": "sup-rostech", "name": "РосТех Снаб", "country": "Россия", "rating": 4.6, "lead_time_days": 2},
    {"id": "sup-digiworld", "name": "DigiWorld Inc", "country": "США", "rating": 4.7, "lead_time_days": 10},
    {"id": "sup-smartdist", "name": "SmartDist", "country": "Россия", "rating": 4.3, "lead_time_days": 5},
    {"id": "sup-eastimport", "name": "ВостокИмпорт", "country": "Россия", "rating": 4.1, "lead_time_days": 18},
    {"id": "sup-techprime", "name": "TechPrime B.V.", "country": "Нидерланды", "rating": 4.8, "lead_time_days": 8},
    {"id": "sup-omnidist", "name": "OmniDist", "country": "ОАЭ", "rating": 4.0, "lead_time_days": 12},
]

CUSTOMER_SEGMENTS = ["premium", "standard", "budget", "b2b"]

# Category -> (brand pool, price range, attribute template)
CATEGORY_CONFIG: dict[str, dict[str, Any]] = {
    "cat-android": {
        "brands": ["brand-samsung", "brand-xiaomi", "brand-huawei"],
        "price_range": (8000, 120000),
        "attrs": {"ram_gb": [4, 6, 8, 12, 16], "storage_gb": [64, 128, 256, 512], "screen_inches": [6.1, 6.4, 6.7, 6.8]},
        "name_templates": ["Смартфон {brand} Galaxy {model}", "Смартфон {brand} Redmi Note {model}", "Смартфон {brand} P{model}"],
    },
    "cat-ios": {
        "brands": ["brand-apple"],
        "price_range": (60000, 180000),
        "attrs": {"storage_gb": [128, 256, 512, 1024], "screen_inches": [6.1, 6.7]},
        "name_templates": ["Apple iPhone {model} Pro", "Apple iPhone {model}"],
    },
    "cat-gaming-laptops": {
        "brands": ["brand-asus", "brand-lenovo", "brand-hp"],
        "price_range": (60000, 250000),
        "attrs": {"ram_gb": [16, 32, 64], "storage_gb": [512, 1024, 2048], "gpu": ["RTX 4060", "RTX 4070", "RTX 4080"]},
        "name_templates": ["Ноутбук {brand} ROG Strix {model}", "Ноутбук {brand} Legion {model}"],
    },
    "cat-business-laptops": {
        "brands": ["brand-lenovo", "brand-hp", "brand-dell"],
        "price_range": (50000, 200000),
        "attrs": {"ram_gb": [8, 16, 32], "storage_gb": [256, 512, 1024]},
        "name_templates": ["Ноутбук {brand} ThinkPad {model}", "Ноутбук {brand} EliteBook {model}"],
    },
    "cat-cases": {
        "brands": ["brand-apple", "brand-samsung", "brand-xiaomi"],
        "price_range": (500, 5000),
        "attrs": {"material": ["силикон", "кожа", "пластик", "TPU"], "color": ["чёрный", "прозрачный", "синий", "красный"]},
        "name_templates": ["Чехол для {brand} {model}", "Защитный чехол {brand} {model}"],
    },
    "cat-cables": {
        "brands": ["brand-anker", "brand-ugreen", "brand-apple"],
        "price_range": (300, 3000),
        "attrs": {"length_m": [0.5, 1.0, 1.5, 2.0], "type": ["USB-C", "Lightning", "MicroUSB", "USB-C to USB-C"]},
        "name_templates": ["Кабель {brand} {model}", "Зарядный кабель {brand} {model}W"],
    },
    "cat-wireless-headphones": {
        "brands": ["brand-sony", "brand-bose", "brand-samsung", "brand-apple"],
        "price_range": (3000, 80000),
        "attrs": {"battery_hours": [20, 24, 30, 36], "anc": [True, False], "driver_mm": [30, 40, 45]},
        "name_templates": ["Наушники {brand} WH-{model}", "Наушники {brand} QuietComfort {model}"],
    },
    "cat-wired-headphones": {
        "brands": ["brand-sony", "brand-jbl", "brand-bose"],
        "price_range": (1000, 30000),
        "attrs": {"impedance_ohm": [16, 32, 64, 250], "driver_mm": [30, 40, 45, 50]},
        "name_templates": ["Наушники {brand} MDR-{model}", "Наушники проводные {brand} {model}"],
    },
    "cat-bluetooth-speakers": {
        "brands": ["brand-jbl", "brand-bose", "brand-sony"],
        "price_range": (2000, 50000),
        "attrs": {"power_w": [5, 10, 20, 30, 60], "battery_hours": [8, 12, 20, 24], "waterproof": [True, False]},
        "name_templates": ["Колонка {brand} Flip {model}", "Колонка {brand} Charge {model}"],
    },
    "cat-mirrorless": {
        "brands": ["brand-sony", "brand-canon"],
        "price_range": (60000, 400000),
        "attrs": {"megapixels": [24, 33, 45, 61], "sensor": ["APS-C", "Full Frame"]},
        "name_templates": ["Фотоаппарат {brand} Alpha A{model}", "Фотоаппарат {brand} EOS R{model}"],
    },
    "cat-dslr": {
        "brands": ["brand-canon", "brand-nikon"],
        "price_range": (30000, 300000),
        "attrs": {"megapixels": [18, 24, 32, 45], "sensor": ["APS-C", "Full Frame"]},
        "name_templates": ["Фотоаппарат {brand} EOS {model}D", "Фотоаппарат {brand} D{model}"],
    },
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def flatten_categories(tree: list[dict], parent_id: str | None = None) -> list[dict]:
    """Recursively flatten the category tree."""
    result = []
    for cat in tree:
        cat["parent_id"] = parent_id
        children = cat.pop("children", [])
        result.append(cat)
        result.extend(flatten_categories(children, parent_id=cat["id"]))
    return result


def generate_sku(category_id: str, index: int) -> str:
    """Generate a unique, readable SKU."""
    prefix = category_id.replace("cat-", "").upper()[:4]
    return f"{prefix}-{index:05d}"


def generate_product(sku: str, category_id: str, brand_id: str, index: int, config: dict) -> dict:
    """Generate a single product dict."""
    brand_name = next(b["name"] for b in BRANDS if b["id"] == brand_id)
    model_num = random.randint(10, 999)
    template = random.choice(config["name_templates"])
    name = template.format(brand=brand_name, model=model_num)

    price_min, price_max = config["price_range"]
    price = round(random.uniform(price_min, price_max), -1)  # Round to 10

    # 20% chance of out-of-stock
    if random.random() < 0.20:
        stock_qty = 0
    else:
        stock_qty = random.randint(1, 500)

    # Build attributes from template
    attrs = {}
    for attr_name, choices in config["attrs"].items():
        attrs[attr_name] = random.choice(choices)

    description = fake.sentence(nb_words=12)

    return {
        "sku": sku,
        "name": name,
        "description": description,
        "price": price,
        "currency": "RUB",
        "stock_qty": stock_qty,
        "attributes": json.dumps(attrs, ensure_ascii=False),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# Neo4j seeding functions
# ---------------------------------------------------------------------------

def clear_database(session: object) -> None:
    """Remove all nodes and relationships."""
    log.info("Clearing database...")
    session.run("MATCH (n) DETACH DELETE n")
    log.info("Database cleared.")


def seed_categories(session: object, categories: list[dict]) -> None:
    """Create Category nodes and PARENT_OF relationships."""
    log.info("Seeding %d categories...", len(categories))
    session.run(
        """
        UNWIND $cats AS cat
        MERGE (c:Category {id: cat.id})
        SET c.name = cat.name,
            c.description = cat.description,
            c.level = cat.level
        """,
        cats=categories,
    )
    # Create hierarchy relationships
    for cat in categories:
        if cat.get("parent_id"):
            session.run(
                """
                MATCH (parent:Category {id: $parent_id})
                MATCH (child:Category {id: $child_id})
                MERGE (parent)-[:PARENT_OF]->(child)
                """,
                parent_id=cat["parent_id"],
                child_id=cat["id"],
            )


def seed_brands(session: object, brands: list[dict]) -> None:
    """Create Brand nodes."""
    log.info("Seeding %d brands...", len(brands))
    session.run(
        """
        UNWIND $brands AS b
        MERGE (br:Brand {id: b.id})
        SET br.name = b.name, br.country = b.country
        """,
        brands=brands,
    )


def seed_suppliers(session: object, suppliers: list[dict]) -> None:
    """Create Supplier nodes."""
    log.info("Seeding %d suppliers...", len(suppliers))
    session.run(
        """
        UNWIND $suppliers AS s
        MERGE (sup:Supplier {id: s.id})
        SET sup.name = s.name,
            sup.country = s.country,
            sup.rating = s.rating,
            sup.lead_time_days = s.lead_time_days
        """,
        suppliers=suppliers,
    )


def seed_products(session: object, products: list[dict], category_map: dict, brand_map: dict) -> None:
    """Create Product nodes and connect to Category and Brand."""
    log.info("Seeding %d products...", len(products))
    # Create nodes
    session.run(
        """
        UNWIND $products AS p
        MERGE (prod:Product {sku: p.sku})
        SET prod.name = p.name,
            prod.description = p.description,
            prod.price = p.price,
            prod.currency = p.currency,
            prod.stock_qty = p.stock_qty,
            prod.attributes = p.attributes,
            prod.updated_at = p.updated_at
        """,
        products=products,
    )
    # Connect to categories and brands
    for prod in products:
        session.run(
            """
            MATCH (p:Product {sku: $sku})
            MATCH (c:Category {id: $cat_id})
            MATCH (b:Brand {id: $brand_id})
            MERGE (p)-[:IN_CATEGORY]->(c)
            MERGE (p)-[:MADE_BY]->(b)
            """,
            sku=prod["sku"],
            cat_id=category_map[prod["sku"]],
            brand_id=brand_map[prod["sku"]],
        )


def seed_supplier_relations(session: object, products: list[dict]) -> None:
    """Create SUPPLIES relationships between Suppliers and Products."""
    log.info("Seeding supplier relationships...")
    relations = []
    for prod in products:
        # Each product has 1-3 suppliers
        num_suppliers = random.randint(1, 3)
        chosen = random.sample(SUPPLIERS, num_suppliers)
        for sup in chosen:
            relations.append({
                "sup_id": sup["id"],
                "sku": prod["sku"],
                "price": round(prod["price"] * random.uniform(0.7, 0.95), -1),
                "lead_time_days": sup["lead_time_days"] + random.randint(-1, 3),
                "available_qty": random.randint(0, 200),
            })
    session.run(
        """
        UNWIND $rels AS r
        MATCH (s:Supplier {id: r.sup_id})
        MATCH (p:Product {sku: r.sku})
        MERGE (s)-[rel:SUPPLIES]->(p)
        SET rel.price = r.price,
            rel.lead_time_days = r.lead_time_days,
            rel.available_qty = r.available_qty
        """,
        rels=relations,
    )


def seed_related_products(session: object, products: list[dict], category_map: dict) -> None:
    """Create reified RelatedProduct nodes and relationships."""
    log.info("Seeding related product relationships...")
    relation_types = ["accessory", "consumable", "bundle", "upsell"]
    sources = ["manual", "co_purchase", "llm"]

    # Group products by category for more realistic relations
    by_category: dict[str, list[str]] = {}
    for prod in products:
        cat = category_map[prod["sku"]]
        by_category.setdefault(cat, []).append(prod["sku"])

    # Also group by parent category for cross-category accessories
    related_pairs: set[tuple[str, str]] = set()
    related_nodes = []

    # Cross-category: smartphones -> cases, cables
    phone_cats = ["cat-android", "cat-ios"]
    accessory_cats = ["cat-cases", "cat-cables"]
    phone_skus = [sku for cat in phone_cats for sku in by_category.get(cat, [])]
    acc_skus = [sku for cat in accessory_cats for sku in by_category.get(cat, [])]

    for phone_sku in phone_skus:
        for _ in range(random.randint(2, 5)):
            if not acc_skus:
                break
            acc_sku = random.choice(acc_skus)
            pair = (phone_sku, acc_sku)
            if pair not in related_pairs:
                related_pairs.add(pair)
                rel_id = str(uuid.uuid4())
                related_nodes.append({
                    "id": rel_id,
                    "from_sku": phone_sku,
                    "to_sku": acc_sku,
                    "relation_type": "accessory",
                    "confidence": round(random.uniform(0.5, 1.0), 3),
                    "support": round(random.uniform(0.01, 0.3), 3),
                    "lift": round(random.uniform(1.0, 5.0), 2),
                    "source": random.choice(sources),
                })

    # Cameras -> accessories (headphones as sound monitors, cables)
    cam_skus = [sku for cat in ["cat-mirrorless", "cat-dslr"] for sku in by_category.get(cat, [])]
    for cam_sku in cam_skus:
        for _ in range(random.randint(1, 3)):
            if not acc_skus:
                break
            acc_sku = random.choice(acc_skus)
            pair = (cam_sku, acc_sku)
            if pair not in related_pairs:
                related_pairs.add(pair)
                rel_id = str(uuid.uuid4())
                related_nodes.append({
                    "id": rel_id,
                    "from_sku": cam_sku,
                    "to_sku": acc_sku,
                    "relation_type": "accessory",
                    "confidence": round(random.uniform(0.3, 0.8), 3),
                    "support": round(random.uniform(0.01, 0.2), 3),
                    "lift": round(random.uniform(1.0, 3.0), 2),
                    "source": random.choice(sources),
                })

    # Same-category upsells and bundles
    for cat_id, skus in by_category.items():
        if len(skus) < 2:
            continue
        for sku in skus:
            for _ in range(random.randint(1, 3)):
                other = random.choice(skus)
                if other == sku:
                    continue
                pair = (sku, other)
                if pair not in related_pairs:
                    related_pairs.add(pair)
                    rel_id = str(uuid.uuid4())
                    related_nodes.append({
                        "id": rel_id,
                        "from_sku": sku,
                        "to_sku": other,
                        "relation_type": random.choice(["upsell", "bundle"]),
                        "confidence": round(random.uniform(0.3, 0.9), 3),
                        "support": round(random.uniform(0.01, 0.25), 3),
                        "lift": round(random.uniform(1.0, 4.0), 2),
                        "source": random.choice(sources),
                    })

    log.info("Creating %d RelatedProduct nodes...", len(related_nodes))
    # Create RelatedProduct nodes and relationships in batches
    batch_size = 100
    for i in range(0, len(related_nodes), batch_size):
        batch = related_nodes[i : i + batch_size]
        session.run(
            """
            UNWIND $rels AS r
            MATCH (from:Product {sku: r.from_sku})
            MATCH (to:Product {sku: r.to_sku})
            MERGE (rp:RelatedProduct {id: r.id})
            SET rp.relation_type = r.relation_type,
                rp.confidence = r.confidence,
                rp.support = r.support,
                rp.lift = r.lift,
                rp.source = r.source
            MERGE (from)-[:HAS_RELATED]->(rp)
            MERGE (rp)-[:REFERS_TO]->(to)
            """,
            rels=batch,
        )


def seed_analog_relations(session: object, products: list[dict], category_map: dict) -> None:
    """Create ANALOG_OF relationships for out-of-stock products."""
    log.info("Seeding ANALOG_OF relationships...")
    by_category: dict[str, list[dict]] = {}
    for prod in products:
        cat = category_map[prod["sku"]]
        by_category.setdefault(cat, []).append(prod)

    analog_pairs: set[tuple[str, str]] = set()
    analog_rels = []

    out_of_stock = [p for p in products if p["stock_qty"] == 0]
    reasons = [
        "Схожие технические характеристики",
        "Аналогичный ценовой сегмент",
        "Аналог от другого производителя",
        "Схожие пользовательские отзывы",
    ]

    for prod in out_of_stock:
        cat = category_map[prod["sku"]]
        candidates = [p for p in by_category.get(cat, []) if p["sku"] != prod["sku"]]
        if not candidates:
            continue
        for analog in random.sample(candidates, min(3, len(candidates))):
            pair = (prod["sku"], analog["sku"])
            if pair not in analog_pairs:
                analog_pairs.add(pair)
                analog_pairs.add((analog["sku"], prod["sku"]))  # symmetric
                analog_rels.append({
                    "from_sku": prod["sku"],
                    "to_sku": analog["sku"],
                    "similarity": round(random.uniform(0.5, 1.0), 3),
                    "reason": random.choice(reasons),
                })

    log.info("Creating %d ANALOG_OF relationships...", len(analog_rels))
    if analog_rels:
        session.run(
            """
            UNWIND $rels AS r
            MATCH (from:Product {sku: r.from_sku})
            MATCH (to:Product {sku: r.to_sku})
            MERGE (from)-[a:ANALOG_OF]->(to)
            SET a.similarity = r.similarity, a.reason = r.reason
            MERGE (to)-[a2:ANALOG_OF]->(from)
            SET a2.similarity = r.similarity, a2.reason = r.reason
            """,
            rels=analog_rels,
        )


def seed_customers(session: object, num_customers: int, products: list[dict]) -> None:
    """Create Customer nodes and PURCHASED relationships."""
    log.info("Seeding %d customers...", num_customers)
    customers = [
        {"id": f"cust-{i:04d}", "segment": random.choice(CUSTOMER_SEGMENTS)}
        for i in range(num_customers)
    ]
    session.run(
        """
        UNWIND $customers AS c
        MERGE (cust:Customer {id: c.id})
        SET cust.segment = c.segment
        """,
        customers=customers,
    )

    # Generate purchase history
    purchases = []
    base_date = datetime.now(timezone.utc) - timedelta(days=365)
    for customer in customers:
        num_purchases = random.randint(3, 20)
        bought = random.sample(products, min(num_purchases, len(products)))
        for prod in bought:
            ts = base_date + timedelta(
                days=random.randint(0, 365),
                hours=random.randint(0, 23),
            )
            purchases.append({
                "customer_id": customer["id"],
                "sku": prod["sku"],
                "qty": random.randint(1, 5),
                "ts": ts.isoformat(),
            })

    log.info("Creating %d purchase records...", len(purchases))
    batch_size = 500
    for i in range(0, len(purchases), batch_size):
        batch = purchases[i : i + batch_size]
        session.run(
            """
            UNWIND $purchases AS p
            MATCH (c:Customer {id: p.customer_id})
            MATCH (prod:Product {sku: p.sku})
            MERGE (c)-[r:PURCHASED {ts: p.ts}]->(prod)
            SET r.qty = p.qty
            """,
            purchases=batch,
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    """Entry point."""
    parser = argparse.ArgumentParser(description="Seed Neo4j with product catalog data")
    parser.add_argument("--products", type=int, default=int(os.getenv("SEED_PRODUCTS", "200")),
                        help="Number of products to generate")
    parser.add_argument("--customers", type=int, default=int(os.getenv("SEED_CUSTOMERS", "50")),
                        help="Number of customers to generate")
    parser.add_argument("--clear", action="store_true", help="Clear database before seeding")
    args = parser.parse_args()

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "changeme123")
    db = os.getenv("NEO4J_DATABASE", "neo4j")

    log.info("Connecting to Neo4j at %s", uri)
    driver = GraphDatabase.driver(uri, auth=(user, password))

    # Wait for Neo4j
    for attempt in range(30):
        try:
            with driver.session() as s:
                s.run("RETURN 1")
            break
        except Exception:  # noqa: BLE001
            log.warning("Waiting for Neo4j... attempt %d/30", attempt + 1)
            time.sleep(2)

    # Flatten category tree
    import copy
    categories = flatten_categories(copy.deepcopy(CATEGORY_TREE))
    leaf_categories = [c for c in categories if c["id"] in CATEGORY_CONFIG]

    # Generate products
    all_products: list[dict] = []
    category_map: dict[str, str] = {}  # sku -> category_id
    brand_map: dict[str, str] = {}  # sku -> brand_id

    products_per_category = max(1, args.products // len(leaf_categories))
    counter = 1

    for cat in leaf_categories:
        config = CATEGORY_CONFIG[cat["id"]]
        for _ in range(products_per_category):
            brand_id = random.choice(config["brands"])
            sku = generate_sku(cat["id"], counter)
            prod = generate_product(sku, cat["id"], brand_id, counter, config)
            all_products.append(prod)
            category_map[sku] = cat["id"]
            brand_map[sku] = brand_id
            counter += 1

    # Ensure we have at least args.products
    while len(all_products) < args.products:
        cat = random.choice(leaf_categories)
        config = CATEGORY_CONFIG[cat["id"]]
        brand_id = random.choice(config["brands"])
        sku = generate_sku(cat["id"], counter)
        prod = generate_product(sku, cat["id"], brand_id, counter, config)
        all_products.append(prod)
        category_map[sku] = cat["id"]
        brand_map[sku] = brand_id
        counter += 1

    log.info("Generated %d products across %d leaf categories", len(all_products), len(leaf_categories))
    out_of_stock_count = sum(1 for p in all_products if p["stock_qty"] == 0)
    log.info("Out of stock: %d (%.1f%%)", out_of_stock_count, 100 * out_of_stock_count / len(all_products))

    with driver.session(database=db) as session:
        if args.clear:
            clear_database(session)

        seed_categories(session, categories)
        seed_brands(session, BRANDS)
        seed_suppliers(session, SUPPLIERS)
        seed_products(session, all_products, category_map, brand_map)
        seed_supplier_relations(session, all_products)
        seed_related_products(session, all_products, category_map)
        seed_analog_relations(session, all_products, category_map)
        seed_customers(session, args.customers, all_products)

    driver.close()
    log.info("Seeding complete! %d products, %d customers", len(all_products), args.customers)


if __name__ == "__main__":
    main()
