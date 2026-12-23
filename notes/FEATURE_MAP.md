# 기능–코드–테스트 매핑

한 행 = 기능 하나. 수정한 파일을 「코드」 칸에서 찾아 그 행의 테스트를 먼저 돌린다. 「공용」이거나 매핑에 없는 파일이면 전체를 돌린다.
「테스트」 칸의 꼴은 `T-ID → 테스트 이름`이고 여러 개는 `<br>`로 나눈다. ID 규칙은 CLAUDE.md 「고유 ID」를 따른다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_inactive_product_is_hidden | 문제1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list<br>catalog/models.py:Product | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name | 문제1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names<br>templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_are_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_are_shortened<br>T-CATALOG-003-FUNC-003 → test_r3_five_ingredients | 문제1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total<br>templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_only_open_stores_are_added<br>T-CATALOG-004-FUNC-002 → test_r4_stock_only_in_closed_store_is_sold_out<br>T-CATALOG-004-FUNC-003 → test_r4_one_left_is_not_sold_out | 문제1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary<br>templates/catalog/product_list.html | T-CATALOG-005-FUNC-001 → test_r5_average_without_hidden_review_rounds_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_no_review<br>T-CATALOG-005-FUNC-003 → test_r5_only_hidden_review<br>T-CATALOG-005-FUNC-004 → test_r5_one_review | 문제1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html<br>catalog/urls.py<br>catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 문제1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list<br>catalog/models.py:Product | T-CATALOG-007-FUNC-001 → test_r7_changed_stock_is_shown_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_new_review_is_shown_on_next_request | 문제1 R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/shop_views.py:product_detail<br>catalog/models.py:Product.rating_summary<br>templates/catalog/product_detail.html | T-CATALOG-008-FUNC-001 → test_r8_detail_rating<br>T-CATALOG-008-FUNC-002 → test_r8_detail_without_review | 문제1 R8 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 상품만 보인다 | catalog/views.py:product_list | T-CATALOG-009-FUNC-001 → test_r9_selected_category_only | 문제1 R9 |
| F-CATALOG-010 | 목록 제목 옆의 「N개」가 보이는 줄 수와 같다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-010-FUNC-001 → test_r10_count_matches_rows | 문제1 R10 |
| F-CATALOG-011 | 각 줄의 종류 이름과 정가가 그 상품의 값으로 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-011-FUNC-001 → test_r11_category_name_and_price | 문제1 R11 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list<br>catalog/models.py:Product | T-CATALOG-012-REG-001 → test_g1_query_count_does_not_grow_with_products | 문제1 G1 |
| F-COMMON-001 | 홈 · 목록 · 상세 화면이 열린다 (공용) | 공용: templates/base.html · templates/partials/nav_extra.html · bakery/urls.py · bakery/settings.py | T-COMMON-001-FUNC-001 → test_pages_open | 공통 |
| F-COMMON-002 | 모든 화면의 머리글에서 회원 등급을 고를 수 있고 화면이 열린다 (공용) | 공용: templates/partials/header_extra.html · catalog/shop_views.py:set_tier · catalog/context_processors.py | T-COMMON-002-FUNC-001 → test_p5_tier_can_be_chosen_on_every_screen | 문제2 P5 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/templatetags/member.py:member_price<br>catalog/shop_views.py:product_detail, cart_view, order_create<br>templates/catalog/product_list.html<br>templates/partials/header_extra.html | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price | 문제2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:member_price<br>catalog/shop_views.py:product_detail, cart_view, order_create | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 문제2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view, order_create<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_order_lines_and_total<br>T-PRICING-003-FUNC-002 → test_p3_cart_lines_and_total | 문제2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 공용: templates/partials/header_extra.html<br>catalog/templatetags/member.py | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | 문제2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:product_detail, cart_view, order_create<br>catalog/templatetags/member.py:member_price | T-PRICING-005-REG-001 → test_c1_cart_price_equals_detail_price | 문제2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/templatetags/member.py<br>catalog/shop_views.py<br>templates/partials/header_extra.html<br>templates/catalog/product_list.html | T-PRICING-006-REG-001 → test_g1_all_screens_follow_the_setting | 문제2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/templatetags/member.py<br>catalog/shop_views.py<br>templates/partials/header_extra.html | T-PRICING-007-REG-001 → test_g2_rate_is_read_in_one_place_and_not_written | 문제2 G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new<br>templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_is_saved_with_notification | 문제3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_opening_hours | 문제3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_needs_two_hours_lead | 문제3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 문제3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_from_one_to_ten | 문제3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_is_rejected<br>T-PICKUP-006-FUNC-002 → test_rp6_other_day_is_not_counted | 문제3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_only_first_message_is_shown | 문제3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_only_closed_weekday_is_rejected | 문제3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day | 문제3 C2 |
| F-PICKUP-010 | 하루 한도는 같은 매장 · 같은 상품의 예약만 센다 | reservations/views.py:reservation_new | T-PICKUP-010-FUNC-001 → test_sep_other_store_and_product_are_not_counted | 문제3 SEP |
| F-PICKUP-011 | 한도를 따로 정하지 않은 상품은 하루 20개까지 받는다 | reservations/views.py:reservation_new<br>bakery/settings.py | T-PICKUP-011-FUNC-001 → test_def_default_daily_limit_is_twenty | 문제3 DEF |
