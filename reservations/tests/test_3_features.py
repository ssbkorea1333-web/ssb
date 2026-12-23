"""문제 3 회귀 테스트 — 고치기 전후 모두 통과해야 하는 픽업 예약 기능.

지금 = 2026-12-01(화) 14:00. 픽업 날짜는 화~토로 잡는다(휴무 요일 판단은 재현 테스트가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, product, reserve, saved_counts

NOW = "2026-12-01 14:00"
WALNUT = "walnut-campagne"
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


def over(remaining):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {remaining}개)."


def prior(store, slug, quantity, when):
    """먼저 있던 예약 한 건."""
    Reservation.objects.create(store=store, product=product(slug), quantity=quantity, pickup_at=at(when), created_at=at(NOW))


class PickupCase(TestCase):
    """본점(08:00~20:00, 월요일 휴무)과 호두 깜빠뉴. 테스트 메서드는 두지 않는다."""

    def setUp(self):
        self.store = make_pickup_store("본점")
        self.category = make_category("빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", self.category, slug=WALNUT)

    def limit(self, daily_limit, store=None, item=None):
        DailyCapacity.objects.create(store=store or self.store, product=item or self.walnut, daily_limit=daily_limit)

    def check(self, quantity, date, time, expected, slug=WALNUT):
        """화면에 예약을 보내고 결과 문구와 늘어난 저장 수를 확인한다."""
        before = saved_counts()
        result = reserve(self.client, self.store, slug, quantity, date, time)
        if expected == DONE:
            self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")
            added = 1
        else:
            self.assertEqual(result["message"], expected)
            added = 0
        self.assertEqual(saved_counts(), {key: count + added for key, count in before.items()})


class PickupFeatureTest(PickupCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_is_saved_with_notification(self):
        with frozen_now(NOW):
            # Given: 본점 · 호두 깜빠뉴, 저장된 예약 없음
            # When: 수요일 11:00, 2개
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-02", "11:00")
        # Then: 확인 번호가 보이고 예약 1건 · 알림 1건
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        self.assertEqual(result["message"], f"예약 완료: 확인 번호 {Reservation.objects.get().confirmation_code}")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_opening_hours(self):
        # Given: 본점 08:00~20:00
        with frozen_now(NOW):
            for time, expected in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:
                with self.subTest(time=time):
                    self.check(1, "2026-12-02", time, expected)  # When · Then

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_needs_two_hours_lead(self):
        # Given: 지금 14:00
        with frozen_now(NOW):
            for time, expected in [("16:00", DONE), ("15:59", MSG_LEAD)]:
                with self.subTest(time=time):
                    self.check(1, "2026-12-01", time, expected)  # When · Then

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 오늘 12-01
        with frozen_now(NOW):
            for date, expected in [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS), ("2026-11-28", MSG_DAYS)]:
                with self.subTest(date=date):
                    self.check(1, date, "11:00", expected)  # When · Then

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_from_one_to_ten(self):
        # Given: 저장된 예약 없음
        with frozen_now(NOW):
            for quantity, expected in [(1, DONE), (10, DONE), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
                with self.subTest(quantity=quantity):
                    self.check(quantity, "2026-12-02", "11:00", expected)  # When · Then

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_is_rejected(self):
        # Given: 한도 12개, 같은 시각에 10개(6 + 4)
        self.limit(12)
        prior(self.store, WALNUT, 6, "2026-12-02 11:00")
        prior(self.store, WALNUT, 4, "2026-12-02 11:00")
        with frozen_now(NOW):
            for quantity, expected in [(3, over(2)), (2, DONE)]:
                with self.subTest(quantity=quantity):
                    self.check(quantity, "2026-12-02", "11:00", expected)  # When · Then

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-002
    def test_rp6_other_day_is_not_counted(self):
        # Given: 한도 12개, 다른 날(12-03)에 10개
        self.limit(12)
        prior(self.store, WALNUT, 10, "2026-12-03 11:00")
        with frozen_now(NOW):
            self.check(10, "2026-12-02", "11:00", DONE)  # When · Then

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_first_message_is_shown(self):
        # Given: 한도 12개, 아래 두 시각에는 이미 10개
        self.limit(12)
        prior(self.store, WALNUT, 10, "2026-12-01 15:00")
        prior(self.store, WALNUT, 10, "2026-12-02 19:31")
        rows = [
            ("수량 + 8일째 + 영업시간", 11, "2026-12-09", "07:59", MSG_QUANTITY),
            ("8일째 + 영업시간", 1, "2026-12-09", "07:59", MSG_DAYS),
            ("영업시간 + 2시간", 1, "2026-12-01", "07:59", MSG_HOURS),
            ("2시간 + 한도", 3, "2026-12-01", "15:00", MSG_LEAD),
            ("영업시간 + 한도", 3, "2026-12-02", "19:31", MSG_HOURS),
        ]
        with frozen_now(NOW):
            for name, quantity, date, time, expected in rows:
                with self.subTest(broken=name):
                    self.check(quantity, date, time, expected)  # When · Then

    # 기능: 하루 한도는 같은 매장 · 같은 상품의 예약만 센다 (SEP) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_sep_other_store_and_product_are_not_counted(self):
        # Given: 한도 12개. 12-02에는 다른 매장에 10개, 12-03에는 다른 상품에 10개
        self.limit(12)
        other_store = make_pickup_store("수원점")
        make_product("버터 식빵", self.category, slug="butter-loaf")
        prior(other_store, WALNUT, 10, "2026-12-02 11:00")
        prior(self.store, "butter-loaf", 10, "2026-12-03 11:00")
        with frozen_now(NOW):
            for name, date in [("다른 매장", "2026-12-02"), ("다른 상품", "2026-12-03")]:
                with self.subTest(other=name):
                    self.check(10, date, "11:00", DONE)  # When · Then

    # 기능: 한도를 따로 정하지 않은 상품은 하루 20개까지 받는다 (DEF) · F-PICKUP-011 · T-PICKUP-011-FUNC-001
    def test_def_default_daily_limit_is_twenty(self):
        # Given: 한도 행 없음. 12-02에 10개, 12-03에 20개
        prior(self.store, WALNUT, 10, "2026-12-02 11:00")
        prior(self.store, WALNUT, 20, "2026-12-03 11:00")
        with frozen_now(NOW):
            for date, quantity, expected in [("2026-12-02", 10, DONE), ("2026-12-03", 1, over(0))]:
                with self.subTest(date=date, quantity=quantity):
                    self.check(quantity, date, "11:00", expected)  # When · Then
