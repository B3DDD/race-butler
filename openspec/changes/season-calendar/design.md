# Design: F02 赛事卡与我的赛季赛历

## Context

- F01 引入了 `app/butler_api.py` 与 SQLite；本变更沿用同一 app 与 `data/butler.db`。
- 赛事与公告快照来自本地 mock `race-api`（8101，见 `docs/参赛方案-v3-提交包与缺口.md` §5）。
- 当前没有账号系统，user_id 来自 `X-Demo-User`。

## Goals / Non-Goals

- Goals：按用户赛季列表、批量导入、字段证据透传、同周冲突。
- Non-Goals：报名交易、实时抓取、真实赛事数据更新（mock）。

## Decisions

- **只存关系**：`race` 数据仍以 mock race-api 为准；SQLite 只存 `season_race(user_id, race_id, added_at)`。
- **导入原子性**：先校验所有 race_id 存在，任一不存在 → 400，不写任何一条。1–20 的上限避免批量过大。
- **冲突**：读取时按 `date.fromisoformat(race_date).isocalendar()[:2]` 分组；不落表，避免陈旧。
- **证据**：原样透传 race-api 的 `evidence` 对象（source / as_of / simulated）。
- **搜索**：`GET /api/races?q=&month=YYYY-MM&province=` 用子串匹配 + 月份过滤；结果最多 50 条。
- **id 规则**：mock race_id 用 `run-2026-hangzhou` 这类稳定字符串。

## Data Model

```sql
CREATE TABLE season_race (
  user_id TEXT NOT NULL,
  race_id TEXT NOT NULL,
  added_at TEXT NOT NULL,
  PRIMARY KEY (user_id, race_id)
);
```

## API

| Method | Path | 返回 |
|---|---|---|
| GET | `/api/races?q=&month=&province=` | 赛事卡摘要列表 |
| GET | `/api/races/{id}` | 完整赛事卡 + evidence |
| POST | `/api/season/races` | `{added, existing, conflicts}` |
| GET | `/api/season` | `{races, conflicts}` |

### v1 接口核对

`docs/API-contract.md` 第 2 节已列出上述四个接口。沿用冻结字段，调用示例和验收用例记录在这里。

| 请求 | 行为 | `tests/test_season_calendar.py` |
|---|---|---|
| GET /api/races | `q` 匹配赛事名、城市或 ID 的子串，可叠加月份和省份，过滤后最多 50 场 | `test_search`、`test_search_limit_after_filtering` |
| GET /api/races/{id} | 返回完整卡片，卡片的 `evidence` 适用于来自同一快照的所有字段 | `test_race_detail`、`test_missing_entry_close_is_null_everywhere` |
| POST /api/season/races | `added`、`existing` 是按输入顺序去重的 ID 数组。整批通过才写入，返回完整赛季的冲突 | `test_import_nine_and_retry`、`test_missing_rejects_whole_batch`、`test_concurrent_import` |
| GET /api/season | 按日期升序，同日按 ID 排序。缺日期排末尾且不参与分组，`week` 使用 ISO 周年和周号 | `test_season_sorted_and_isolated`、`test_weekend_conflict_across_imports`、`test_iso_week_year_and_date_changes` |

本地 `race-api` 的 `GET /races` 返回完整合成快照。BFF 每次读一次快照，导入校验和冲突计算共用它，不受搜索上限影响。缺少旧赛季已引用的赛事或没有可核验的来源时返回 503，避免把不完整赛历当成完整结果。

用已准备好 `requirements.txt` 依赖的环境，在仓库根目录初始化并启动本地服务。种子已入库，只有重建合成快照时才需运行 `python scripts/gen_mock_seed.py`。

```bash
python -m app.seed
python -m uvicorn mocks.race_api:app --host 127.0.0.1 --port 8101
# 在另一个终端中启动 BFF
python -m uvicorn app.butler_api:app --host 127.0.0.1 --port 8000
```

```bash
base=http://127.0.0.1:8000/api
user='X-Demo-User: u01'
curl -sS -H "$user" "$base/races?month=2027-03"
curl -sS -H "$user" "$base/races/run-2026-hangzhou"
curl -sS -H "$user" -H 'Content-Type: application/json' "$base/season/races" \
  -d '{"race_ids":["run-2027-suzhou","run-2027-wuxi","run-2027-nanjing"]}'
curl -sS -H "$user" "$base/season"
```

空赛季中导入这三场后，3 月 13 日苏州与 14 日无锡同属 `2027-W10`，20 日南京属于下一周。

## Risks / Trade-offs

- [race-api 不可用] → 返回 503 与明确 message，不返回空列表冒充。
- [数据缺字段] → null + evidence；前端显示「无数据」。
- [时区] → 只用日期字符串比较，不做时刻转换。

## Migration Plan

新增表；无迁移。若改 schema 先开新 change。

## Open Questions

无。
