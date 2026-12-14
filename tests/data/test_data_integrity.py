"""
Todays-Coffee 정적 데이터(SSOT) 무결성 검증 테스트
- 브라우저(E2E) 실행 전, JSON 스키마·수치 범위·외래키 참조 오류를 사전 차단(Hard Stop)합니다.
"""

import json
from pathlib import Path
import pytest

DATA_DIR = Path(__file__).resolve().parents[2] / "src" / "data"


def load_json(filename: str) -> list[dict]:
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


MENUS = load_json("menus.json")
BEANS = load_json("beans.json")
BRANDS = load_json("brands.json")


@pytest.mark.parametrize(
    ("filename", "records", "required_keys"),
    [
        (
            "menus.json",
            MENUS,
            {"id", "name", "brand", "brandId", "category", "calories", "sugar", "caffeine", "protein", "volume", "description", "beanId", "boundaryTag"},
        ),
        (
            "beans.json",
            BEANS,
            {"id", "name", "brand", "brandId", "roast", "acidity", "body", "tags", "description"},
        ),
        (
            "brands.json",
            BRANDS,
            {"id", "name", "nameEn", "color", "secondaryColor", "description", "tagline", "americanoInfo", "features"},
        ),
    ],
)
def test_json_required_keys_and_unique_ids(filename: str, records: list[dict], required_keys: set[str]):
    """모든 JSON 레코드는 빈 목록이 아니어야 하며, 필수 키 누락과 ID 중복이 없어야 합니다."""
    assert len(records) > 0, f"{filename} 데이터가 비어 있습니다."

    ids = [item.get("id") for item in records]
    assert len(ids) == len(set(ids)), f"{filename}에 중복된 id가 존재합니다."

    for item in records:
        missing = required_keys - set(item.keys())
        assert not missing, f"{filename} ({item.get('id')}) 필수 키 누락: {missing}"


def test_menu_nutrition_ranges_and_foreign_keys():
    """음료의 영양성분은 음수가 아니어야 하며, brandId/beanId 참조가 유효해야 합니다."""
    brand_ids = {b["id"] for b in BRANDS}
    bean_ids = {b["id"] for b in BEANS}

    for menu in MENUS:
        menu_id = menu["id"]
        for field in ("calories", "sugar", "caffeine", "protein"):
            assert isinstance(menu[field], (int, float)) and menu[field] >= 0, (
                f"{menu_id}의 {field} 값 오류: {menu[field]}"
            )
        assert isinstance(menu["volume"], (int, float)) and menu["volume"] > 0, f"{menu_id} 용량 오류"
        assert menu["brandId"] in brand_ids, f"{menu_id}에 존재하지 않는 brandId: {menu['brandId']}"

        if menu["beanId"] is not None:
            assert menu["beanId"] in bean_ids, f"{menu_id}에 존재하지 않는 beanId: {menu['beanId']}"


def test_bean_ratings_and_brand_specs():
    """원두 도트 점수(1~5 정수)와 브랜드 기준 아메리카노 스펙·외래키가 유효해야 합니다."""
    brand_ids = {b["id"] for b in BRANDS}

    for bean in BEANS:
        assert bean["brandId"] in brand_ids, f"{bean['id']}에 존재하지 않는 brandId: {bean['brandId']}"
        for metric in ("roast", "acidity", "body"):
            val = bean[metric]
            assert isinstance(val, int) and 1 <= val <= 5, f"{bean['id']} {metric} 범위 오류: {val}"

    for brand in BRANDS:
        info = brand["americanoInfo"]
        for key in ("volume", "price", "pricePer100ml"):
            assert isinstance(info[key], (int, float)) and info[key] > 0, f"{brand['id']} {key} 오류"
