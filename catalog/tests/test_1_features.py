"""문제 1 회귀 테스트 — 상품 목록을 고친 뒤에도 그대로여야 하는 기능.

기대값은 업무 규칙(docs/rules-1.md)과 체크리스트(notes/keep-1.md)의 정답 데이터셋이다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

ROW_COUNT = re.compile(r'id="row-count">\s*(.*?)\s*</span>')
DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return read_rows(response.content)

    def cell(self, column, **product):
        make_product("확인 상품", self.cake, **product)
        return self.rows()[0][column]


class VisibleProductTest(ProductListTest):
    # 판매 중인 상품만 목록에 보인다 · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    def test_r1_inactive_product_is_hidden(self):
        for i in range(1, 6):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("중지 상품", self.cake, is_active=False)

        shown = names(self.rows())

        self.assertEqual(len(shown), 5)
        self.assertNotIn("중지 상품", shown)


class OrderTest(ProductListTest):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)

        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])


class IngredientTest(ProductListTest):
    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    def test_r3_three_ingredients_are_all_shown(self):
        shown = self.cell("ingredients", ingredients=["호두", "버터", "달걀"])

        self.assertEqual(shown, "달걀, 버터, 호두")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 · F-CATALOG-003 · T-CATALOG-003-FUNC-002
    def test_r3_four_ingredients_are_shortened(self):
        shown = self.cell("ingredients", ingredients=["호두", "버터", "설탕", "달걀"])

        self.assertEqual(shown, "달걀, 버터, 설탕 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 · F-CATALOG-003 · T-CATALOG-003-FUNC-003
    def test_r3_five_ingredients(self):
        shown = self.cell("ingredients", ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])

        self.assertEqual(shown, "달걀, 밀가루, 버터 외 2개")


class StockTest(ProductListTest):
    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    def test_r4_only_open_stores_are_added(self):
        first, second = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)

        # 리뷰를 함께 넣는다: 재고와 리뷰를 한 번에 합치다 합계가 부풀려지는 실수를 잡는다
        shown = self.cell("stock", stocks=[(first, 3), (second, 4), (closed, 10)], reviews=[4, 5])

        self.assertEqual(shown, "7개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 · F-CATALOG-004 · T-CATALOG-004-FUNC-002
    def test_r4_stock_only_in_closed_store_is_sold_out(self):
        opened, closed = make_store("본점"), make_store("수원점", is_open=False)

        shown = self.cell("stock", stocks=[(opened, 0), (closed, 5)])

        self.assertEqual(shown, "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 · F-CATALOG-004 · T-CATALOG-004-FUNC-003
    def test_r4_one_left_is_not_sold_out(self):
        shown = self.cell("stock", stocks=[(make_store("본점"), 1)])

        self.assertEqual(shown, "1개")


class RatingTest(ProductListTest):
    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    def test_r5_average_without_hidden_review_rounds_half_up(self):
        shown = self.cell("rating", reviews=[4, 4, 5, 4, (1, True)])

        self.assertEqual(shown, "4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 · F-CATALOG-005 · T-CATALOG-005-FUNC-002
    def test_r5_no_review(self):
        self.assertEqual(self.cell("rating"), "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 · F-CATALOG-005 · T-CATALOG-005-FUNC-003
    def test_r5_only_hidden_review(self):
        self.assertEqual(self.cell("rating", reviews=[(1, True)]), "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 · F-CATALOG-005 · T-CATALOG-005-FUNC-004
    def test_r5_one_review(self):
        self.assertEqual(self.cell("rating", reviews=[5]), "5.0 (1)")


class LinkTest(ProductListTest):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다 · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    def test_r6_name_links_to_detail(self):
        make_product("딸기 케이크", self.cake, slug="cake-001")

        href = self.rows()[0]["href"]

        self.assertEqual(href, "/products/cake-001/")
        self.assertContains(self.client.get(href), "딸기 케이크")


class FreshValueTest(ProductListTest):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    def test_r7_changed_stock_is_shown_on_next_request(self):
        first, second = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", self.cake, stocks=[(first, 3), (second, 4)])
        self.assertEqual(self.rows()[0]["stock"], "7개")

        Stock.objects.filter(product=product, store=first).update(quantity=8)

        self.assertEqual(self.rows()[0]["stock"], "12개")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 · F-CATALOG-007 · T-CATALOG-007-FUNC-002
    def test_r7_new_review_is_shown_on_next_request(self):
        product = make_product("호두 롤", self.cake, reviews=[4])
        self.assertEqual(self.rows()[0]["rating"], "4.0 (1)")

        Review.objects.create(product=product, rating=5)

        self.assertEqual(self.rows()[0]["rating"], "4.5 (2)")


class DetailRatingTest(ProductListTest):
    def detail_rating(self, reviews):
        make_product("호두 롤", self.cake, slug="cake-001", reviews=reviews)
        html = self.client.get("/products/cake-001/").content.decode("utf-8")
        return " ".join(DETAIL_RATING.search(html).group(1).split())

    # 상품 상세의 별점도 목록과 같게 보인다 · F-CATALOG-008 · T-CATALOG-008-FUNC-001
    def test_r8_detail_rating(self):
        self.assertEqual(self.detail_rating([4, 4, 5, 4, (1, True)]), "4.3 (4)")

    # 상품 상세의 별점도 목록과 같게 보인다 · F-CATALOG-008 · T-CATALOG-008-FUNC-002
    def test_r8_detail_without_review(self):
        self.assertEqual(self.detail_rating([]), "리뷰 없음")


class CategoryFilterTest(ProductListTest):
    # 종류를 고르면 그 종류의 상품만 보인다 · F-CATALOG-009 · T-CATALOG-009-FUNC-001
    def test_r9_selected_category_only(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        make_product("우유 식빵", bread)

        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])


class RowCountTest(ProductListTest):
    def count_text(self, url):
        return ROW_COUNT.search(self.client.get(url).content.decode("utf-8")).group(1)

    # 목록 제목 옆의 「N개」가 보이는 줄 수와 같다 · F-CATALOG-010 · T-CATALOG-010-FUNC-001
    def test_r10_count_matches_rows(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        make_product("우유 식빵", bread)
        make_product("중지 상품", self.cake, is_active=False)

        self.assertEqual(self.count_text("/products/"), "3개")
        self.assertEqual(self.count_text("/products/?category=cake"), "2개")


class CategoryAndPriceTest(ProductListTest):
    # 각 줄의 종류 이름과 정가가 그 상품의 값으로 보인다 · F-CATALOG-011 · T-CATALOG-011-FUNC-001
    def test_r11_category_name_and_price(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake, price=4350)
        make_product("우유 식빵", bread, price=12000)

        rows = by_name(self.rows())

        self.assertEqual((rows["호두 롤"]["category"], rows["호두 롤"]["price"]), ("케이크", "4,350원"))
        self.assertEqual((rows["우유 식빵"]["category"], rows["우유 식빵"]["price"]), ("식빵", "12,000원"))
