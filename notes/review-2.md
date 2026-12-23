# 문제 2 코드 리뷰 — `baseline-2` 대비

`review-diff` 스킬(수정 대화를 모르는 서브에이전트)의 결과다.

## 결론

필수 수정 없음. 승인한 파일 3개(`catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`)만 바뀌었다.

## 검사 출력 (`check.py 2`)

```
[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개
[회귀 테스트] 5개 중 5개 통과
[재현 테스트] 3개 중 3개 통과
[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과
```

## 확인

| 구분 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 — 테스트 · 검증 도구 · 설정값 그대로 | `git diff baseline-2`, `git status` |
| 기능 | 영향받는 기능 모두 통과, 일반 등급의 `gold` 분기 유지 | 검사 출력, `catalog/shop_views.py` |
| 완료 조건 | 충족 — 설정 참조 1곳 | `catalog/templatetags/member.py:17` |
| 제약 1~4 | 지킴 | 화면 코드에 할인 숫자 · 끝자리 처리 없음 |

## 지적

필수 수정: 없음. 참고: 없음.

## 선별해 실행한 테스트와 이유

| 작업 | 바꾼 파일 | 실행한 테스트 | 이유 |
|---|---|---|---|
| 1 | `catalog/templatetags/member.py` | `test_2_features` · `test_2_problem` | 매핑에서 이 파일에 연결된 회원가 기능 |
| 2 | `catalog/shop_views.py` | 위 둘 + `test_1_features`의 `LinkTest` · `DetailRatingTest` | 상세 뷰를 문제 1의 링크 · 상세 별점도 쓴다 |
| 3 | `templates/partials/header_extra.html` | 전체 `manage.py test` | 매핑에 「공용」 |

## 두 번째 리뷰 — `code-review` 절차 (`baseline-2`..`fixed-2`)

필수 수정 없음. 테스트는 돌리지 않은 정적 리뷰다.

| 축 | 구분 | 파일:줄 | 내용 |
|---|---|---|---|
| Standards | 참고 | `catalog/shop_views.py:63-66`, `:85-88` | 등급 분기가 장바구니와 주문에 똑같이 있다. `member_price`는 일반 등급에도 10원 미만을 버리므로 부르는 쪽이 분기를 지켜야 P1이 유지된다 |
| Standards | 참고 | `catalog/shop_views.py:7` | 뷰가 템플릿 필터 모듈에서 가격 규칙을 가져온다(승인한 추천안대로) |
| Spec | - | - | 지적 없음 |
