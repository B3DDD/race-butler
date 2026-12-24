"""生成固定的合成赛事快照，所有日期仅用于离线演示。"""

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

SEED_DIR = Path(__file__).resolve().parents[1] / "mocks" / "seed"
SEED = "20261224"
# 3 月 13/14 日同周，20 日在下一周。越野赛故意缺失报名截止日。
RACES = [
    ("2026-11-08", "hangzhou", "浙江", "杭州", "西湖马拉松", "全马"),
    ("2027-01-17", "ningbo", "浙江", "宁波", "东钱湖越野赛", "越野 35 km"),
    ("2027-02-21", "xiamen", "福建", "厦门", "环岛半程马拉松", "半马"),
    ("2027-03-13", "suzhou", "江苏", "苏州", "金鸡湖半程马拉松", "半马"),
    ("2027-03-14", "wuxi", "江苏", "无锡", "太湖马拉松", "全马"),
    ("2027-03-20", "nanjing", "江苏", "南京", "秦淮河半程马拉松", "半马"),
    ("2027-04-18", "hangzhou", "浙江", "杭州", "钱塘江马拉松", "全马"),
    ("2027-05-09", "shanghai", "上海", "上海", "滨江半程马拉松", "半马"),
    ("2027-06-06", "qingdao", "山东", "青岛", "海岸马拉松", "全马"),
    ("2027-09-12", "chengdu", "四川", "成都", "锦江马拉松", "全马"),
]


def generate(directory: Path = SEED_DIR) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    cards = []
    for day, slug, province, city, name, distance in RACES:
        race_date = date.fromisoformat(day)
        card = {
            "race_id": f"run-{race_date.year}-{slug}",
            "name": name, "race_date": day, "city": city, "province": province,
            "distance": distance, "grade": "A1" if distance == "全马" else None,
            "entry_open": (race_date - timedelta(days=60)).isoformat(),
        }
        if slug != "ningbo":
            card["entry_close"] = (race_date - timedelta(days=30)).isoformat()
        if slug == "suzhou":
            # 只有这一场的合成快照包含抽签和领物日期，其他场次保留缺失状态。
            card.update(draw_date="2027-02-18", pickup_start="2027-03-12")
        cards.append(card)
    data = (json.dumps(cards, ensure_ascii=False, indent=2) + "\n").encode()
    (directory / "races.json").write_bytes(data)
    manifest = {"seed": SEED, "sha256": {"races.json": hashlib.sha256(data).hexdigest()}}
    (directory / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())


if __name__ == "__main__":
    generate()
