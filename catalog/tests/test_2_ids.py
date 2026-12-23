"""ID 검사 — catalog 테스트와 매핑의 고유 ID가 맞는지 본다(화면 동작은 보지 않는다)."""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = ("CATALOG", "PRICING", "COMMON")


class CatalogIdTest(SimpleTestCase):
    def test_id_format(self):
        self.assertEqual(ids.format_problems("catalog", DOMAINS), [])

    def test_id_is_unique(self):
        self.assertEqual(ids.duplicate_problems(DOMAINS), [])

    def test_map_matches_comments(self):
        self.assertEqual(ids.mismatch_problems("catalog", DOMAINS), [])
