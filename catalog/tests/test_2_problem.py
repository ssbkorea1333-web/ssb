"""문제 2 재현 테스트 — 고치기 전에는 실패가 정상, 고친 뒤 통과.

기대값은 업무 규칙(docs/rules-2.md)으로 계산한다. G1 · G2는 측정과 같은 함수(harness/problems)를 쓴다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard", display_order=1)
        make_product("호두 깜빠뉴", bread, slug="walnut-campagne", price=4350)

    # 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_price_equals_detail_price(self):
        # Given: 골드, 4,350원 2개 → 4,350 × 90 ÷ 100 = 3,915 → 3,910원, × 2 = 7,820원
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When

        # Then
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 {seen['cart_unit']} ≠ 상세 {seen['detail']}")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"합계 {seen['cart_total']} ≠ 주문 {seen['order_total']}")
        self.assertEqual((seen["cart_unit"], seen["cart_line"], seen["cart_total"]), ("3,910원", "7,820원", "7,820원"))

    # 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_the_setting(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 15%
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))  # When

        wrong = {screen: value for screen, (follows, value) in report.items() if not follows}
        self.assertEqual(wrong, {}, f"설정을 따르지 않는 화면 {len(wrong)}곳: {', '.join(wrong)}")  # Then

    # 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_is_read_in_one_place_and_not_written(self):
        found = source_report()  # Given · When: 앱 코드를 훑는다
        reads, literals = found["setting_reads"], found["literals"]

        # Then
        self.assertEqual((len(reads), len(literals)), (1, 0), f"설정 참조 {len(reads)}곳 · 하드코딩 {len(literals)}곳")
