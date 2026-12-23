"""문제 3 재현 테스트 — 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from reservations.tests.flow import frozen_now, make_pickup_store
from reservations.tests.test_3_features import DONE, NOW, WALNUT, PickupCase, over, prior


class PickupProblemTest(PickupCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_only_closed_weekday_is_rejected(self):
        # Given: 본점은 월요일 휴무, 수원점은 일요일 휴무
        main, suwon = self.store, make_pickup_store("수원점", closed_weekday=6)
        rows = [
            ("본점 월요일", main, "2026-12-07", "11:00", "선택한 날(월요일)은 본점 휴무일입니다."),
            ("본점 일요일", main, "2026-12-06", "11:00", DONE),
            ("본점 월요일 + 영업시간 밖", main, "2026-12-07", "07:59", "선택한 날(월요일)은 본점 휴무일입니다."),
            ("수원점 일요일", suwon, "2026-12-06", "11:00", "선택한 날(일요일)은 수원점 휴무일입니다."),
            ("수원점 토요일", suwon, "2026-12-05", "11:00", DONE),
        ]
        with frozen_now(NOW):
            for name, store, date, time, expected in rows:
                with self.subTest(case=name):
                    self.store = store
                    self.check(2, date, time, expected)  # When · Then

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        # Given: 한도 12개. 날마다 먼저 있던 예약 10개
        self.limit(12)
        prior(self.store, WALNUT, 10, "2026-12-02 11:00")
        prior(self.store, WALNUT, 10, "2026-12-03 11:00")
        prior(self.store, WALNUT, 10, "2026-12-04 08:00")  # 서울 08:00은 UTC로 전날
        rows = [("2026-12-02", 3, over(2)), ("2026-12-03", 2, DONE), ("2026-12-04", 3, over(2))]
        with frozen_now(NOW):
            for date, quantity, expected in rows:
                with self.subTest(date=date, quantity=quantity):
                    self.check(quantity, date, "12:00", expected)  # When · Then
