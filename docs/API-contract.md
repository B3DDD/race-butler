# API 契约 v1 · 跑赛管家（P1 SDD）

> 2026-12-24 ｜ **这是跨 7 个 OpenSpec change 的对外接口契约。改它 = 先停下问人（ai-dev-flow 的越界规则）。**
> 只列「必须有的字段」；实现可以只增不改。日期一律 `YYYY-MM-DD`（Asia/Shanghai）；「今天」可注入 `?today=`（仅本地测试）。
> 本地基址：`http://127.0.0.1:8000`。内容类型 `application/json; charset=utf-8`；响应头带 `X-Request-ID`。

## 身份（仅演示）

- 请求头 `X-Demo-User`：`u01` 小周 / `u02` 阿玲 / `u03` 老吴 / `u04` 小雅 / `u05` 大鹏（见 `docs/P1-SDD-plan.md` §4）。
- 缺头 → **401**；访问他人资源 → **404**（不泄露存在性）。
- 这是 hackathon 的 demo 身份；**不是**生产鉴权。生产的样子见 `docs/云端架构-50人赛事助手.md`（JWT / Nginx）。

## 错误体

```json
{"error": {"code": "validation_error", "message": "...", "fields": {"display_name": "必填"}, "missing": []}}
```

- 400 校验 / 未知 id；401 缺身份；404 越权或不存在；409 冲突（若有）；503 上游 race-api / 模型不可用。
- 400 时 `fields` 或 `missing` 至少有一个。

## 1. 档案（F01）

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/profile` | `{profile, documents}`；documents 每项带 `expiry_status`、`days_left` |
| PUT | `/api/profile` | body：`display_name`（必填）、`home_city`（必填）、`emergency_contact`（可选） |
| GET | `/api/documents` | 当前用户的文档 |
| POST | `/api/documents` | `type∈{certificate,medical,insurance}`、`valid_until` 必填、`title`、`issued_at`、可选 `detail`（如 `{"distance":"full","finish_date":"2026-08-01"}`） |
| DELETE | `/api/documents/{id}` | 204 + 写 audit_log |
| GET | `/api/profile/export` | `{profile, documents, exported_at}` |
| DELETE | `/api/profile` | 删档案 + 文档；写 audit_log |

`expiry_status ∈ {valid, expiring_soon, expired}`：`days_left<0` expired；`0..30` expiring_soon；`>30` valid。

## 2. 赛事卡与我的赛季（F02）

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/races?q=&month=YYYY-MM&province=` | 搜索结果（最多 50） |
| GET | `/api/races/{id}` | 完整赛事卡 + `evidence` |
| POST | `/api/season/races` | body `{"race_ids":["..."…]}`（1–20）；返回 `{added, existing, conflicts}`；未知 id → 400 `error.missing` |
| GET | `/api/season` | `{races:[...按 race_date 升序], conflicts:[{week, race_ids}]}` |

赛事卡必要字段：`race_id, name, race_date, city, province, distance, grade, entry_open, entry_close`；可选 `draw_date, pickup_start, eligibility_rules, gear_required`。
`evidence` 至少 `{source, as_of, simulated}`；缺字段 = `null`，**不编**。

## 3. 时间线（F03）

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/timeline` | `{tasks:[{id, race_id, race_name, kind, title, due_date, status, completed_at, days_left}]}` |
| GET | `/api/timeline/today?window=7` | window ∈ 1–30；只含 `today ≤ due_date ≤ today+window` 且未完成，按 due_date 升序 |
| POST | `/api/tasks/{id}/complete` | `{id,status:"done",completed_at}` |
| POST | `/api/tasks/{id}/uncomplete` | 状态回 pending |

`kind ∈ {entry_open, entry_close, draw, pickup, race_day, week_before}`；`days_left = due_date − today`。

## 4. 提醒（F04）

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/reminders?from=&to=` | 默认 `[today−7, today+30]`；`{items:[{id,task_id,race_name,title,due_date,scheduled_for,offset,acked_at}]}` |
| POST | `/api/reminders/{id}/ack` | 设置 `acked_at` |
| GET | `/api/calendar.ics` | `text/calendar; charset=utf-8`；VEVENT 至少含 UID、DTSTART;VALUE=DATE、SUMMARY |

提醒 offset ∈ {7,3,1,0}；`UNIQUE(task_id, offset)`；无外网 / 无模型也可用。

## 5. 资格核查（F05）

`GET /api/eligibility?race_id=`

```json
{
  "user_id": "u03",
  "status": "eligible | ineligible | unknown",
  "race_id": "run-2026-hangzhou",
  "race_name": "…",
  "rules_checked": [
    {"kind": "certificate", "passed": true, "requirement": "24个月内1次全马", "actual": "…"}
  ],
  "reasons": [],
  "evidence": []
}
```

不带 `race_id` → `{items:[<每场以上结构>]}`。**status 只能由规则计算，不调 LLM。**
缺规则或资料 → `unknown`；任一规则 false → `ineligible`；全 true → `eligible`。

## 6. 公告变更（F06）

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/races/{id}/announcements` | 版本列表 `{items:[{version, published_at, fields, evidence}]}` |
| GET | `/api/changes?all=0` | 默认只返回当前 user 的赛季内赛事；每条 `{id, race_id, race_name, from_version, to_version, field_path, old_value, new_value, kind, published_at, evidence}`；kind ∈ {added, modified, removed} |
| POST | `/api/changes/{id}/ack` | 已读（幂等） |
| GET | `/api/changes/summary` | `{"unread": N}` |

## 7. 装包清单（F07）

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/packing?race_id=` | `{items:[{id,name,zone,required,state,change_flag}], summary:{total,packed,to_buy,missing}}` |
| POST | `/api/packing/{item_id}/state` | body `{"state":"owned|to_buy|packed"}`；需带 `race_id`（query 或 body） |

`zone ∈ {on_body,in_bag,drop_bag,change_bag}`；`change_flag ∈ {null,"new","removed"}`；`removed` 不计入 total；
`state` 无记录视为 `unset`。无 gear 数据 → `{items:[], message:"该赛事的强装数据未录入"}`（200）。

## 8. 运营与演示（E 系工位，尚未冻结）

- `GET /healthz` → 200。
- 5 题任务入口（E5）尚未定 schema；可在实现 `contest-harness` 时新增 `/api/task/run`，**不要**改上面 1–7 的字段。
- 任何新增 / 修改对外接口：在 `openspec/changes/<name>/design.md` 记录理由 + 版本；属越界改动先问用户。

## 9. 演示用户（seed 约定）

| id | 名字 | 一句话 |
|---|---|---|
| u01 | 小周 | 赛季 9 场，其中 2 场同周末 |
| u02 | 阿玲 | 8 场，2 场公告更新过 |
| u03 | 老吴 | 想报 6 场，需核查证书/体检 |
| u04 | 小雅 | 刚中签 1 场，跨城（P1 彩蛋） |
| u05 | 大鹏 | 赛前 1 周，越野，强装更新 |

`seed_demo.py` 幂等；所有数据是合成/快照，带 `simulated` 标记。
