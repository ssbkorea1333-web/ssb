"""고유 ID 검사의 공통 로직 — 매핑(notes/FEATURE_MAP.md)과 테스트 주석의 ID를 견준다.

앱마다 test_N_ids.py가 자기 앱의 DOMAIN만 넘겨 부른다(다른 문제를 만드는 중이어도 서로 걸리지 않게).
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
FEATURE_ID = re.compile(r"F-(CATALOG|PRICING|PICKUP|COMMON)-(\d{3})")
TEST_ID = re.compile(r"T-(CATALOG|PRICING|PICKUP|COMMON)-(\d{3})-(FUNC|REG|INT|PERF)-(\d{3})")


def map_rows():
    """[(기능 ID, [(테스트 ID, 테스트 이름)])] — 매핑 표의 행."""
    rows = []
    for line in (APP / "notes" / "FEATURE_MAP.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells[0].startswith("F-"):
            continue
        entries = cells[3].split("<br>") if len(cells) > 3 else []
        tests = [tuple(part.strip() for part in entry.split("→", 1)) for entry in entries if entry.strip()]
        rows.append((cells[0], tests))
    return rows


def comment_tags(app_name):
    """{테스트 ID: (기능 ID 목록, 테스트 이름)}와 형식 · 중복 문제 목록 — 테스트 바로 위 주석에서 읽는다."""
    tags, problems = {}, []
    for file in sorted((APP / app_name / "tests").glob("test_*.py")):
        comment = []
        for line in file.read_text(encoding="utf-8").splitlines():
            text = line.strip()
            if text.startswith(("#", "@")):
                comment.append(text)
                continue
            found = re.match(r"def (test_\w+)\(", text)
            if found:
                joined = " ".join(c for c in comment if c.startswith("#"))
                for token in re.findall(r"\bT-[\w-]+", joined):
                    if not TEST_ID.fullmatch(token):
                        problems.append(f"{file.name}: 테스트 ID 형식이 아니다 {token}")
                    elif token in tags:
                        problems.append(f"{file.name}: 테스트 ID 중복 {token}")
                    else:
                        features = [m.group(0) for m in FEATURE_ID.finditer(joined)]
                        tags[token] = (features, found.group(1))
            comment = []
    return tags, problems


def format_problems(app_name, domains):
    problems = comment_tags(app_name)[1]
    for feature, tests in map_rows():
        match = FEATURE_ID.fullmatch(feature)
        if not match:
            problems.append(f"매핑: 기능 ID 형식이 아니다 {feature}")
            continue
        if match.group(1) not in domains:
            continue
        for entry in tests:
            found = TEST_ID.fullmatch(entry[0]) if len(entry) == 2 else None
            if not found or found.group(1, 2) != match.group(1, 2):
                problems.append(f"매핑 {feature}: 테스트 칸의 꼴이나 번호가 다르다 {' → '.join(entry)}")
    return problems


def duplicate_problems(domains):
    rows = map_rows()
    features = [feature for feature, _ in rows]
    tests = [entry[0] for _, entries in rows for entry in entries]
    return [f"매핑: 중복 {value}" for value in sorted({v for v in features + tests if (features + tests).count(v) > 1})
            if value.split("-")[1] in domains]


def mismatch_problems(app_name, domains):
    """테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다."""
    tags, _ = comment_tags(app_name)
    filled = {feature: dict(e for e in tests if len(e) == 2)
              for feature, tests in map_rows() if tests and feature.split("-")[1] in domains}
    problems = []
    for feature, tests in filled.items():
        for test_id, name in tests.items():
            if test_id not in tags:
                problems.append(f"매핑 {feature}: 주석에 없는 테스트 ID {test_id}")
            elif tags[test_id][1] != name or feature not in tags[test_id][0]:
                problems.append(f"{test_id}: 매핑({feature} · {name})과 주석({tags[test_id]})이 다르다")
    known = {feature for feature, _ in map_rows()}
    for test_id, (features, name) in tags.items():
        if test_id.split("-")[1] not in domains:
            continue
        for feature in features:
            if feature not in known:
                problems.append(f"{name}: 매핑에 없는 기능 ID {feature}")
            elif feature in filled and test_id not in filled[feature]:
                problems.append(f"{name}: 매핑 {feature}에 없는 테스트 ID {test_id}")
    return problems
