# 문제 1 원인 분석 — 상품 목록이 느리다

코드는 고치지 않았다. 줄 번호는 분석한 때의 코드 기준이다.

## 1. 요청이 지나가는 길

| 순서 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py:4` → `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:27-40` | 판매 중 상품을 `category__display_order`, `name` 순으로 준비. 종류 선택이면 `Category`를 한 번 더 읽는다(:33). `category_nav()`(:9-13) |
| 템플릿 | `templates/catalog/product_list.html:17-31` | 상품마다 한 줄. 칸마다 모델 속성을 부른다 |
| 모델 | `catalog/models.py:51-72` | `ingredient_names` · `stock_total` · `rating_summary`가 부를 때마다 쿼리를 낸다 |

`catalog/context_processors.py:6-13`은 세션(서명 쿠키)만 읽어 쿼리가 없다.

## 2. 왜 느린가

뷰는 상품만 읽고, 나머지는 화면을 그리면서 상품 한 줄마다 따로 읽는다(N+1 쿼리).

| 언제 | 코드 | 쿼리 |
|---|---|---|
| 요청당 1번 | 상품 목록 (`product_list.html:5` `products\|length`에서 실행, :17은 같은 결과를 다시 씀) | 1 |
| 요청당 1번 | `category_nav()` (:8) | 1 |
| 종류 선택일 때 | `get_object_or_404(Category)` (`views.py:33`) | 1 |
| 상품마다 | `product.category.name` (:20) | 1 |
| 상품마다 | `ingredient_names` (:23 → `models.py:54`) | 1 |
| 상품마다 | `stock_total` (:24 → `models.py:62`, `with`라 한 번) | 1 |
| 상품마다 | `rating_summary` **두 번** (:27의 `if`와 출력 → `models.py:68`) | 2 |

계산식: 전체 = 5 × 상품 수 + 2, 종류 선택 = 5 × 상품 수 + 3

| 화면 | 상품 수 | 계산 | 측정(`measure-repro.json`) |
|---|---|---|---|
| 케이크 | 20 | 103 | 103 |
| 식빵·하드빵 | 120 | 603 | 603 |
| 전체 | 600 | 3,002 | 3,002 |

세 화면 모두 일치한다.

## 3. 어떻게 고칠까

`ingredients.order_by()`, `stocks.filter()`, `reviews.filter()`는 미리 읽어 둔 결과(prefetch)를 쓰지 않고 새 쿼리를 낸다. 그래서 뷰만 고쳐서는 줄지 않는다.

### 방법 A (추천) — 관련 데이터를 한꺼번에 미리 읽기

- `catalog/models.py`: 목록용 prefetch 정의를 모델 쪽에 둔다(영업 매장 재고, 숨김 아닌 리뷰를 `to_attr`로). 세 속성은 미리 읽은 값이 있으면 그것으로 계산하고, 없으면 지금처럼 쿼리한다. 재료는 `self.ingredients.all()`을 이름으로 정렬한다.
- `catalog/views.py`: `select_related("category")`와 위 prefetch를 붙인다.
- 템플릿은 그대로.
- 예상 쿼리: 상품 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 버튼 1 = 5번, 종류 선택이면 6번 (추측: 고친 뒤 측정으로 확인). G1의 8개 이하를 만족한다.
- 파일 2개.

주의할 점
- 상품 상세는 prefetch 없이 `rating_summary`를 부르므로, 미리 읽은 값이 없을 때의 경로를 남겨야 한다.
- 「영업 매장」「숨김 제외」 조건은 `models.py` 한 곳에 둔다. 뷰에 따로 적으면 조건이 두 벌이 되고, 뮤테이션 `closed-store-stock`(models.py의 `store__is_open=True`를 바꿈)이 목록 경로를 건드리지 못한다.
- 상품 600개의 리뷰 · 재고 행을 메모리로 읽는다. 지금 규모에서는 문제없을 것으로 본다(추측).

### 방법 B — DB에서 합계를 계산해 오기

- `views.py`에서 `Subquery`로 재고 합 · 별점 합 · 리뷰 수를 붙이고(`annotate`), 재료는 prefetch 한다. 템플릿은 새 값 이름을 읽고, 표시 형식(반올림 · 「리뷰 없음」)은 `models.py`의 함수를 함께 쓴다.
- 예상 쿼리: 3~4번(추측).
- 파일 3개 (`views.py` · `models.py` · `product_list.html`).
- 위험: 재고와 리뷰를 JOIN으로 함께 집계하면 합계가 부풀려진다(뮤테이션 `inflated-aggregate`). `Subquery`로 나눠야 해서 코드가 더 어렵다.
- 모델 속성이 annotate 값을 읽게 하면 템플릿을 안 고치고 2개 파일로도 되지만, 속성에 두 가지 경로가 생기는 것은 A와 같고 쿼리는 더 복잡하다.

**추천: A.** 바꾸는 파일이 적고(2개), 집계 · 반올림 계산식이 그대로라 화면 값이 달라질 여지가 작다.

두 방법 모두 페이지를 나누지 않고 결과를 저장해 두지 않는다(제약 1 · 2, R7).

## 4. 영향 범위

| 바꿀 코드 | 쓰는 곳 |
|---|---|
| `views.product_list` | 상품 목록(전체 · 종류 선택)만. `catalog/urls.py:9` |
| `Product.ingredient_names` | 목록 `product_list.html:23`만. 상세는 `shop_views.py:24`가 따로 읽는다 |
| `Product.stock_total` | 목록 `product_list.html:24`만. 상세는 `shop_views.py:25`가 따로 읽는다 |
| `Product.rating_summary` | 목록 `product_list.html:27`, **상세 `product_detail.html:21`** |

함께 영향받는 화면: 상품 상세 `/products/<slug>/`의 리뷰 제목 옆 별점.

영향 없음: 홈(`category_nav`는 안 바꾼다), 장바구니 · 주문, 픽업 예약.

### 사용처 검색 결과 (왜 `views.py` · `models.py`인가)

검색 범위: 수정 전 코드의 `catalog/` · `reservations/` · `bakery/` · `templates/` · `harness/`(테스트 제외). 바꿀 코드의 이름과 관계 이름(`.ingredients` · `.stocks` · `.reviews`)을 검색했다.

| 검색한 이름 | 정의 | 쓰는 곳 | 판단 |
|---|---|---|---|
| `product_list` (뷰) | `catalog/views.py:27` | `catalog/urls.py:9` | 목록의 상품을 읽는 곳이 이 뷰다. 미리 읽기를 여기에 붙여야 한다 → **고친다** |
| `catalog:product_list` (주소 이름) | `catalog/urls.py:9` | `base.html:54`, `home.html:11 · 13`, `order_complete.html:20`, `product_detail.html:5`, `product_list.html:7 · 9` | 링크라 영향 없음 |
| `ingredient_names` | `catalog/models.py:52` | `product_list.html:23` | 안에서 `order_by`로 새 쿼리(`:54`) → **고친다** |
| `stock_total` | `catalog/models.py:60` | `product_list.html:24` | 안에서 `filter`로 새 쿼리(`:62`) → **고친다** |
| `rating_summary` | `catalog/models.py:66` | `product_list.html:27`(두 번), `product_detail.html:21` | 안에서 `filter`로 새 쿼리(`:68`) → **고친다**, 상세도 확인 대상 |

- 상품 상세는 재료 · 재고 · 리뷰를 `catalog/shop_views.py:24-26`에서 따로 읽는다 → 고치지 않는다.
- `catalog/seeding.py:72 · 99 · 141`의 `.ingredients`는 데이터를 만들 때 쓰는 연결 표라 화면과 무관하다.
- `harness/`와 `bakery/diagnostics.py`에서 나온 것은 검증 도구의 파일 목록 · 뮤테이션 문자열 · 설명 글이라 앱의 사용처가 아니다.
- 결론: 검색 뒤에도 추천안은 같다(방법 A, 수정 파일 `catalog/views.py` · `catalog/models.py`). 검증 기준 `harness/CONTRACT-1.md` 「원인 분석 추천안」에도 같은 근거가 적혀 있다.

## 5. 지킬 기능 후보 (`notes/keep-1.md`에 적을 것)

지금 체크리스트에는 「품절」 한 줄만 있다.

- 판매 중지 상품은 목록에 안 보인다 (R1)
- 종류 순서, 그 안에서 상품명 가나다순 (R2)
- 재료는 가나다순 3개까지, 더 있으면 「외 N개」 — 경계 3개 · 4개 (R3)
- 재고는 영업 매장만 더한다 (R4)
- 별점은 숨김 리뷰를 뺀 반올림 평균과 리뷰 수, 없으면 「리뷰 없음」 (R5)
- 상품명을 누르면 상세로 간다 (R6)
- 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7)
- 상품 상세의 별점도 같은 값이 보인다 (새 기능)
- 종류를 고르면 그 종류의 상품만 보인다 (새 기능)
- 목록 제목 옆의 「N개」가 줄 수와 같다 (새 기능)
- 각 줄의 종류 이름과 정가가 맞게 보인다 (새 기능)

## 6. 범위 밖에서 본 것

`catalog/shop_views.py:70`과 `:92`의 골드 할인 계산이 서로 다르다. 요청 2의 영역으로 보여 이번에는 건드리지 않는다.
