from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Iterator
from xml.etree import ElementTree as ET


CATEGORIES = [
    {
        "id": 1,
        "name": "Чай",
        "is_active": True,
    },
    {
        "id": 2,
        "name": "Посуда",
        "is_active": True,
    },
    {
        "id": 3,
        "name": "Подарочные наборы",
        "is_active": False,
    },
]


PRODUCTS = [
    {
        "id": 101,
        "name": 'Чай "Лес & травы" <сбор №1>',
        "slug": "les-i-travy",
        "category_id": 1,
        "price": "490.00",
        "old_price": "590.00",
        "stock": 12,
        "description": "Вкус: мята & чабрец > классический чай",
        "image_url": "https://example.test/media/tea-101.jpg",
        "is_active": True,
    },
    {
        "id": 102,
        "name": "Чайник стеклянный",
        "slug": "glass-teapot",
        "category_id": 2,
        "price": "1500.00",
        "old_price": "1400.00",
        "stock": 0,
        "description": "Стеклянный чайник объёмом 800 мл",
        "image_url": "https://example.test/media/teapot-102.jpg",
        "is_active": True,
    },
    {
        "id": 103,
        "name": "Скрытый товар",
        "slug": "hidden-product",
        "category_id": 1,
        "price": "350.00",
        "old_price": None,
        "stock": 5,
        "description": "Товар отключён администратором",
        "image_url": "https://example.test/media/product-103.jpg",
        "is_active": False,
    },
    {
        "id": 104,
        "name": "Пробник чая",
        "slug": "tea-sample",
        "category_id": 1,
        "price": "0.00",
        "old_price": None,
        "stock": 30,
        "description": "Бесплатный пробник",
        "image_url": "https://example.test/media/product-104.jpg",
        "is_active": True,
    },
    {
        "id": 105,
        "name": "Чашка фарфоровая",
        "slug": "porcelain-cup",
        "category_id": 2,
        "price": "700.00",
        "old_price": "900.00",
        "stock": 4,
        "description": "Фарфоровая чашка",
        "image_url": None,
        "is_active": True,
    },
    {
        "id": 106,
        "name": "Подарочный набор",
        "slug": "gift-set",
        "category_id": 3,
        "price": "2500.00",
        "old_price": "3000.00",
        "stock": 2,
        "description": "Товар находится в неактивной категории",
        "image_url": "https://example.test/media/product-106.jpg",
        "is_active": True,
    },
    {
        "id": 107,
        "name": "Чай улун молочный",
        "slug": "milk-oolong",
        "category_id": 1,
        "price": "700.50",
        "old_price": None,
        "stock": 3,
        "description": "",
        "image_url": "https://example.test/media/product-107.jpg",
        "is_active": True,
    },
]


def _parse_positive_decimal(value: object) -> Decimal | None:
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None

    if not parsed.is_finite() or parsed <= 0:
        return None

    return parsed


def _format_price(value: Decimal) -> str:
    return format(value.quantize(Decimal("0.01")), "f")


def _format_generated_at(generated_at: datetime | str) -> str:
    if isinstance(generated_at, datetime):
        return generated_at.strftime("%Y-%m-%d %H:%M")

    return str(generated_at)


def _has_valid_image_url(product: dict) -> bool:
    image_url = product.get("image_url")
    return isinstance(image_url, str) and image_url.startswith(("http://", "https://"))


def _has_name(product: dict) -> bool:
    return bool(str(product.get("name") or "").strip())


def _has_slug(product: dict) -> bool:
    return bool(str(product.get("slug") or "").strip())


def _is_available(product: dict) -> bool:
    try:
        return int(product.get("stock") or 0) > 0
    except (TypeError, ValueError):
        return False


def _sort_product_key(product: dict) -> tuple:
    product_id = product.get("id")
    if isinstance(product_id, int):
        return 0, product_id

    return 1, str(product_id)


def _eligible_products(products: list, categories_by_id: dict) -> Iterator[tuple]:
    seen_ids = set()

    for product in sorted(products, key=_sort_product_key):
        product_id = product.get("id")
        if product_id is None:
            continue

        if not product.get("is_active"):
            continue

        if not _has_name(product):
            continue

        if not _has_slug(product):
            continue

        category = categories_by_id.get(product.get("category_id"))
        if not category or not category.get("is_active"):
            continue

        price = _parse_positive_decimal(product.get("price"))
        if price is None:
            continue

        if not _has_valid_image_url(product):
            continue

        if product_id in seen_ids:
            continue
        seen_ids.add(product_id)

        yield product, category, price


def build_yml(products: list, categories: list, generated_at: datetime | str) -> str:
    categories_by_id = {category["id"]: category for category in categories}
    eligible_products = list(_eligible_products(products, categories_by_id))
    used_category_ids = {product["category_id"] for product, _, _ in eligible_products}

    yml_catalog = ET.Element(
        "yml_catalog",
        {"date": _format_generated_at(generated_at)},
    )
    shop = ET.SubElement(yml_catalog, "shop")

    ET.SubElement(shop, "name").text = "Test Shop"
    ET.SubElement(shop, "company").text = "Test Company"
    ET.SubElement(shop, "url").text = "https://example.test"

    currencies = ET.SubElement(shop, "currencies")
    ET.SubElement(currencies, "currency", {"id": "RUB", "rate": "1"})

    categories_node = ET.SubElement(shop, "categories")
    for category in sorted(categories, key=lambda item: item["id"]):
        if category["id"] in used_category_ids:
            ET.SubElement(
                categories_node,
                "category",
                {"id": str(category["id"])},
            ).text = category["name"]

    offers = ET.SubElement(shop, "offers")
    for product, _, price in eligible_products:
        offer = ET.SubElement(
            offers,
            "offer",
            {
                "id": str(product["id"]),
                "available": "true" if _is_available(product) else "false",
            },
        )

        ET.SubElement(offer, "url").text = (
            f"https://example.test/products/{product['slug']}/"
        )
        ET.SubElement(offer, "price").text = _format_price(price)

        old_price = _parse_positive_decimal(product.get("old_price"))
        if old_price is not None and old_price > price:
            ET.SubElement(offer, "oldprice").text = _format_price(old_price)

        ET.SubElement(offer, "currencyId").text = "RUB"
        ET.SubElement(offer, "categoryId").text = str(product["category_id"])

        ET.SubElement(offer, "picture").text = product["image_url"]

        ET.SubElement(offer, "name").text = product["name"]

        if product.get("description"):
            ET.SubElement(offer, "description").text = product["description"]

    return ET.tostring(
        yml_catalog,
        encoding="unicode",
        xml_declaration=True,
        short_empty_elements=False,
    )


if __name__ == "__main__":
    result = build_yml(
        products=PRODUCTS,
        categories=CATEGORIES,
        generated_at=datetime(2026, 6, 18, 12, 0),
    )

    print(result)
