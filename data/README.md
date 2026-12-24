# data 说明（赛事信息质检版，2026-12-18）

## 现有文件

| 文件 | 行数 | 来源 | 说明 |
|---|---|---|---|
| `events_runChina_2026.csv` | 430 | 中国马拉松官网公开接口 | 2026 赛历；字段 `raceId, raceName, raceGrade, raceTime, raceAddress, raceItem, raceScale` |
| `raw/runchina_competitions.json` | 3,058 | 同上（2017–2026 全量） | 原始 JSON |
| `raw/runchina_competitions.partial.json` | — | 抓取临时文件 | 可删 |
| `cases.jsonl` / `cases_bad.jsonl` | 60 / 3 | 旧方案（海关单，P1 合成数据） | 待新方向重做，或保留为无关文件 |

## 口径差异（如实记录）

- 田协 12/19 公告：2026 年 **492 场**（254 A / 67 B / 171 C）。
- 官网平台 2026-12-18 抓取：**430 场**（A 229 / B 53 / C 属地办赛 119 / 系列赛 29）。
- **差 62 场**：可能是平台未同步或口径不同；不硬凑。后续可从田协目录补齐。

## 下一步字段与来源（待定）

待补：主办单位、报名起止、抽签日、报名链接、报名费/名额。
来源候选：中国马拉松官网、赛事官网/官方公众号公告、报名平台（最酷等）。

## 复现

```powershell
node scripts/fetch_runchina_catalog.mjs    # 需要 Node（DSH bundled 即可）
```

数据为公开来源快照，不含真实用户数据。
