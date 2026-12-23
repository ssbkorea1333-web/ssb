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
