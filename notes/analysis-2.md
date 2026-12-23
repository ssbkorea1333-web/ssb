# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

## 결론

회원가를 네 곳에서 따로 계산한다. 장바구니는 설정을 읽지 않고 반올림해 3,920원, 상세는 설정을 읽고 버려 3,910원이다. 배너는 「10%」를 직접 적었다.

## 지나온 길

| 화면 | 주소 → 뷰 → 템플릿 (파일:줄) | 계산 |
|---|---|---|
| 목록 | catalog/urls.py:9 → views.py:27-45 → product_list.html:2,22 → templatetags/member.py:14-18 | 설정 읽기, 버림 |
| 상세 | urls.py:10 → shop_views.py:14-28 (계산 17-19) → product_detail.html:9 | 설정 읽기, 버림 |
| 장바구니 | urls.py:12 → shop_views.py:59-75 (계산 68-73) → cart.html:13,15,20 | 0.9 하드코딩, ROUND_HALF_UP |
| 주문 | urls.py:15 → shop_views.py:78-101 (계산 91-97) → urls.py:16 → shop_views.py:104-106 → order_complete.html:12,14,19 | 0.9 하드코딩, 버림 |
| 헤더 배너 | settings.py:43 → context_processors.py:6-13 → base.html:57 → header_extra.html:11 | 「10%」 고정 문구 |
| 설정 | bakery/settings.py:69 `{"basic": 0, "gold": 10}` | |

예약 화면(reservations/new.html, done.html)도 base.html을 거쳐 배너가 실행된다.

## 계산 (골드, 호두 깜빠뉴 4,350원 2개)

| 곳 | 식 | 10% 단가 / 합계 | 15%로 설정만 바꾸면 |
|---|---|---|---|
| 목록 · 상세 | 4350×(100−r)//100 → 10원 미만 버림 | 3,910 | 3,690 (따름) |
| 장바구니 | Decimal(4350×0.9)=3915 → 10원 단위 ROUND_HALF_UP | 3,920 / 7,840 | 3,920 (안 따름) |
| 주문 | int(4350×0.9)//10×10 | 3,910 / 7,820 | 3,910 (안 따름) |
| 배너 | 고정 문구 | 10% | 10% (안 따름) |

4350×0.9는 파이썬에서 정확히 3915.0이다. 차이의 원인은 부동소수점 오차가 아니라 반올림 방식이다.

## 고칠 방법 두 가지

### A. 계산을 templatetags/member.py에 모은다 (추천)

- member.py: `discount_rate(tier)` 하나만 설정을 읽는다. `member_price`가 이것을 쓰고, `discount_rate`를 필터로도 등록한다.
- shop_views.py: 상세 · 장바구니 · 주문이 `member_price`를 부른다. 안 쓰게 되는 Decimal · settings import는 지운다.
- header_extra.html: `{% load member %}` 뒤 `골드 회원 {{ member_tier|discount_rate }}% 할인`.
- 파일 3개. 예상: 네 금액 3,910원, 합계 · 주문 7,820원, 15%에서 5/5, 설정 참조 1곳, 하드코딩 0곳.
- 약점: 뷰가 templatetags 모듈을 가져다 쓴다.

### B. 새 catalog/pricing.py에 모은다

- pricing.py(새 파일)에 `discount_rate` · `member_price`. shop_views.py, member.py, header_extra.html을 고친다.
- 파일 4개. 예상 결과는 A와 같다. 계층은 더 깔끔하다.

### 선택

업무 규칙과 제약 1~4를 둘 다 지키므로 파일이 적은 A를 택한다.

### 깨지기 쉬운 곳

- 일반 등급에 `member_price`를 그대로 적용하면 2,995원이 2,990원이 된다(P1 위반). 장바구니 · 주문의 `tier == "gold"` 분기를 남긴다.
- 배너는 모든 화면에서 실행된다. 템플릿 오류가 나면 예약 화면까지 깨진다.
- source_report()는 .html의 주석과 .py의 docstring에 있는 `0.9` · `10%`도 센다. 새 주석에 쓰지 않는다. 설정 접근 줄도 한 곳만 둔다.
- 뮤테이션 `when: before`는 지금 코드의 문자열을 찾는다. 3단계 베이스라인에서 돌린다.

## 할인율을 15%로 바꾸려면 (지금 코드)

4곳: settings.py:69(설정) · shop_views.py:70(장바구니) · shop_views.py:92(주문) · header_extra.html:11(배너).
장바구니는 숫자만 0.85로 바꿔도 3,700원이 되어 규칙 값 3,690원과 다르다(계산 방식도 고쳐야 한다).
고친 뒤에는 설정 1곳이다. 설정값 변경은 운영팀 몫이다(제약 3).

## 함께 확인할 것

`shop_views.py:product_detail`은 문제 1의 상세 별점(F-CATALOG-006 · 008)도 쓴다. 수정 뒤 그 테스트도 돌린다.
