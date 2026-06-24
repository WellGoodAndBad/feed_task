from datetime import datetime
from xml.etree import ElementTree as ET
import unittest

from feed_task import CATEGORIES, PRODUCTS, build_yml


class BuildYmlTests(unittest.TestCase):
    def setUp(self):
        self.xml = build_yml(
            PRODUCTS,
            CATEGORIES,
            datetime(2026, 6, 23, 15, 30),
        )
        self.root = ET.fromstring(self.xml)
        self.shop = self.root.find("shop")
        self.offers = self.shop.find("offers").findall("offer")

    def offers_by_id(self):
        return {offer.attrib["id"]: offer for offer in self.offers}

    def test_builds_yml_catalog_with_formatted_date(self):
        self.assertTrue(self.xml.startswith("<?xml version='1.0' encoding='UTF-8'?>"))
        self.assertEqual(self.root.tag, "yml_catalog")
        self.assertEqual(self.root.attrib["date"], "2026-06-23 15:30")

    def test_outputs_currencies_and_categories_before_offers(self):
        child_tags = [child.tag for child in self.shop]

        self.assertLess(child_tags.index("currencies"), child_tags.index("categories"))
        self.assertLess(child_tags.index("categories"), child_tags.index("offers"))

    def test_filters_products_that_should_not_be_exported(self):
        self.assertEqual(
            set(self.offers_by_id()),
            {"101", "102", "107"},
        )

    def test_sorts_offers_by_id(self):
        self.assertEqual(
            [offer.attrib["id"] for offer in self.offers],
            ["101", "102", "107"],
        )

    def test_outputs_unique_used_categories_only(self):
        categories = self.shop.find("categories").findall("category")

        self.assertEqual(
            [(category.attrib["id"], category.text) for category in categories],
            [("1", "Чай"), ("2", "Посуда")],
        )

    def test_sorts_categories_by_id(self):
        xml = build_yml(PRODUCTS, list(reversed(CATEGORIES)), datetime(2026, 6, 23, 15, 30))
        root = ET.fromstring(xml)
        categories = root.find("shop").find("categories").findall("category")

        self.assertEqual(
            [(category.attrib["id"], category.text) for category in categories],
            [("1", "Чай"), ("2", "Посуда")],
        )

    def test_formats_price_with_dot_and_valid_oldprice_only(self):
        offers = self.offers_by_id()

        self.assertEqual(offers["101"].findtext("price"), "490.00")
        self.assertEqual(offers["101"].findtext("oldprice"), "590.00")
        self.assertEqual(offers["102"].findtext("price"), "1500.00")
        self.assertIsNone(offers["102"].find("oldprice"))

    def test_sets_available_from_stock(self):
        offers = self.offers_by_id()

        self.assertEqual(offers["101"].attrib["available"], "true")
        self.assertEqual(offers["102"].attrib["available"], "false")

    def test_escapes_xml_special_characters(self):
        self.assertIn('"Лес &amp; травы" &lt;сбор №1&gt;', self.xml)
        self.assertIn("мята &amp; чабрец &gt; классический чай", self.xml)

        offer = self.offers_by_id()["101"]
        self.assertEqual(offer.findtext("name"), 'Чай "Лес & травы" <сбор №1>')
        self.assertEqual(
            offer.findtext("description"),
            "Вкус: мята & чабрец > классический чай",
        )

    def test_omits_empty_description(self):
        offers = self.offers_by_id()

        self.assertIsNone(offers["107"].find("description"))

    def test_filters_product_without_valid_image_url(self):
        products = [
            {
                **PRODUCTS[0],
                "id": 201,
                "image_url": "ftp://example.test/media/product-201.jpg",
            },
            {
                **PRODUCTS[0],
                "id": 202,
                "image_url": "",
            },
        ]

        xml = build_yml(products, CATEGORIES, datetime(2026, 6, 23, 15, 30))
        root = ET.fromstring(xml)
        offers = root.find("shop").find("offers").findall("offer")

        self.assertEqual(offers, [])

    def test_filters_product_without_name(self):
        products = [
            {
                **PRODUCTS[0],
                "id": 201,
                "name": " ",
            }
        ]

        xml = build_yml(products, CATEGORIES, datetime(2026, 6, 23, 15, 30))
        root = ET.fromstring(xml)
        offers = root.find("shop").find("offers").findall("offer")

        self.assertEqual(offers, [])

    def test_malformed_products_do_not_break_feed(self):
        products = [
            {
                **PRODUCTS[0],
                "id": None,
            },
            {
                **PRODUCTS[0],
                "id": 201,
                "slug": "",
            },
            {
                **PRODUCTS[0],
                "id": 202,
                "price": "not-a-price",
            },
            {
                **PRODUCTS[0],
                "id": 203,
                "stock": "unknown",
            },
        ]

        xml = build_yml(products, CATEGORIES, datetime(2026, 6, 23, 15, 30))
        root = ET.fromstring(xml)
        offers = root.find("shop").find("offers").findall("offer")

        self.assertEqual([offer.attrib["id"] for offer in offers], ["203"])
        self.assertEqual(offers[0].attrib["available"], "false")

    def test_invalid_duplicate_id_does_not_hide_valid_product(self):
        products = [
            {
                **PRODUCTS[0],
                "id": 201,
                "price": "0.00",
            },
            {
                **PRODUCTS[0],
                "id": 201,
                "slug": "valid-duplicate",
            },
        ]

        xml = build_yml(products, CATEGORIES, datetime(2026, 6, 23, 15, 30))
        root = ET.fromstring(xml)
        offers = root.find("shop").find("offers").findall("offer")

        self.assertEqual([offer.attrib["id"] for offer in offers], ["201"])
        self.assertEqual(
            offers[0].findtext("url"),
            "https://example.test/products/valid-duplicate/",
        )


if __name__ == "__main__":
    unittest.main()
