"""문제 2 회귀 테스트 — 회원가를 고친 뒤에도 그대로여야 하는 기능.

기대값은 업무 규칙(docs/rules-2.md)과 체크리스트(notes/keep-2.md)의 정답 데이터셋이다.
버릴 끝자리가 있는 정가의 장바구니 금액은 지금 틀린 값이라 재현 테스트(C1)가 맡는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier
from reservations.tests.flow import frozen_now, make_pickup_store

FIVE_PLACES = ("list", "detail", "cart_unit", "order_unit")


class PriceTest(TestCase):
    def setUp(self):
        self.bread = make_category("하드빵", "hard", display_order=1)

    def product(self, slug, price):
        make_product(f"상품 {slug}", self.bread, slug=slug, price=price)
        return slug

    def fill_cart(self, tier, items):
        set_tier(self.client, tier)
        self.client.post("/cart/clear/")
        for slug, quantity in items:
            self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})

    def table(self, html):
        """장바구니 · 주문 표 → {slug: (단가, 줄 금액)}"""
        return {row["slug"]: (row["unit_price"], row["line_total"]) for row in _rows(html, "data-line")}


class BasicPriceTest(PriceTest):
    # 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        cases = [  # Given: (slug, 정가, 등급, 수량, {보이는 곳: 정답})
            ("walnut", 4350, "basic", 2, {**dict.fromkeys(FIVE_PLACES, "4,350원"), "banner": ""}),
            # 같은 상품을 골드로(대조). 장바구니는 C1이 확인한다
            ("walnut-gold", 4350, "gold", 2, dict.fromkeys(("list", "detail", "order_unit"), "3,910원")),
            ("odd", 2995, "basic", 3, {**dict.fromkeys(FIVE_PLACES, "2,995원"), "cart_line": "8,985원",
                                       "cart_total": "8,985원", "order_total": "8,985원", "banner": ""}),
        ]
        for slug, price, tier, quantity, expected in cases:
            with self.subTest(price=price, tier=tier):
                self.product(slug, price)
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)  # When
                self.assertEqual({key: seen[key] for key in expected}, expected)  # Then


class GoldPriceTest(PriceTest):
    # 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        cases = [  # Given: (slug, 정가, 정답, 확인할 곳)
            ("walnut", 4350, "3,910원", ("list", "detail", "order_unit")),
            ("butter", 5000, "4,500원", FIVE_PLACES),
        ]
        for slug, price, expected, places in cases:
            with self.subTest(price=price):
                self.product(slug, price)
                seen = screen_prices(self.client, slug, tier="gold")  # When
                self.assertEqual({key: seen[key] for key in places}, dict.fromkeys(places, expected))  # Then


class LineAndTotalTest(PriceTest):
    # 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_lines_and_total(self):
        self.product("walnut", 4350)  # Given
        self.product("butter", 5000)
        cases = [
            ([("walnut", 2)], {"walnut": ("3,910원", "7,820원")}, "7,820원"),
            ([("walnut", 2), ("butter", 1)],
             {"walnut": ("3,910원", "7,820원"), "butter": ("4,500원", "4,500원")}, "12,320원"),
        ]
        for items, lines, total in cases:
            with self.subTest(items=items):
                self.fill_cart("gold", items)
                page = self.client.post("/order/", follow=True).content.decode("utf-8")  # When
                self.assertEqual(self.table(page), lines)  # Then
                self.assertEqual(_text(page, "order-total"), total)

    # 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_cart_lines_and_total(self):
        self.product("walnut", 4350)  # Given
        self.product("butter", 5000)
        self.product("salt", 3000)
        cases = [
            ("gold", [("butter", 2), ("salt", 1)],
             {"butter": ("4,500원", "9,000원"), "salt": ("2,700원", "2,700원")}, "11,700원"),
            ("basic", [("walnut", 2), ("butter", 1)],
             {"walnut": ("4,350원", "8,700원"), "butter": ("5,000원", "5,000원")}, "13,700원"),
        ]
        for tier, items, lines, total in cases:
            with self.subTest(tier=tier):
                self.fill_cart(tier, items)
                page = self.client.get("/cart/").content.decode("utf-8")  # When
                self.assertEqual(self.table(page), lines)  # Then
                self.assertEqual(_text(page, "cart-total"), total)


class HeaderTest(PriceTest):
    def setUp(self):
        super().setUp()
        self.product("walnut", 4350)
        self.store = make_pickup_store("본점")

    def open_screens(self, tier):
        """등급을 고른 뒤 머리글이 있는 일곱 화면을 연다 → {화면: HTML}"""
        with frozen_now("2026-12-01 14:00"):
            self.fill_cart(tier, [("walnut", 1)])
            responses = {
                "홈": self.client.get("/"),
                "목록": self.client.get("/products/"),
                "상세": self.client.get("/products/walnut/"),
                "장바구니": self.client.get("/cart/"),
                "주문 완료": self.client.post("/order/", follow=True),
                "예약": self.client.get("/reservations/new/"),
                "예약 완료": self.client.post("/reservations/new/", {
                    "store": self.store.pk, "product": "walnut", "quantity": 1,
                    "pickup_date": "2026-12-02", "pickup_time": "11:00",
                }),
            }
        for screen, response in responses.items():
            self.assertEqual(response.status_code, 200, f"{screen} 화면이 열리지 않는다")
        pages = {screen: response.content.decode("utf-8") for screen, response in responses.items()}
        self.assertIn("예약 완료: 확인 번호", pages["예약 완료"])
        return pages

    # 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        pages = self.open_screens("gold")  # Given: 설정 10% · 골드, When: 화면을 연다
        for screen, page in pages.items():
            with self.subTest(screen=screen):
                self.assertEqual(_text(page, "member-banner"), "골드 회원 10% 할인")  # Then

    # 모든 화면의 머리글에서 회원 등급을 고를 수 있고 화면이 열린다 (P5) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_p5_tier_can_be_chosen_on_every_screen(self):
        for tier, has_banner in [("gold", True), ("basic", False)]:  # Given: 고를 등급
            pages = self.open_screens(tier)  # When: 등급을 고르고 화면을 연다
            for screen, page in pages.items():
                with self.subTest(tier=tier, screen=screen):
                    # Then: 고르는 칸이 있고, 고른 등급이 선택돼 있고, 배너는 골드에만 있다
                    self.assertIn('id="tier-apply"', page)
                    self.assertRegex(page, r'<option value="basic"[^>]*>일반</option>')
                    self.assertRegex(page, r'<option value="gold"[^>]*>골드</option>')
                    self.assertRegex(page, rf'<option value="{tier}"\s+selected')
                    self.assertEqual('id="member-banner"' in page, has_banner)
