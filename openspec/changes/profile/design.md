# Design: F01 个人参赛档案

## Context

- 27_SGLang黑客松 目前只有赛前资料与旧「赛事信息质检」代码，没有新的 BFF / 数据层。
- 目标单机离线：FastAPI + SQLite（标准库 `sqlite3`）+ 5 个 demo 用户。
- 本地 API 基址约定 `http://127.0.0.1:8000`，身份用 `X-Demo-User: <user_id>`（比赛 demo 简化；生产 JWT 见 `docs/云端架构-50人赛事助手.md`，不在本变更范围）。

## Goals / Non-Goals

- Goals：按 user_id 的档案与文档 CRUD、有效期状态、导出、删除、审计；零外部依赖。
- Non-Goals：真实登录、体检健康解读、原件上传、跨用户共享。

## Decisions

- **存储**：SQLite 文件 `data/butler.db`，启动时 `CREATE TABLE IF NOT EXISTS`；不用 ORM。理由：离线、零服务、可测试。
- **身份**：仅接受 `X-Demo-User`，值必须在 seed 的 5 个 demo id 内；缺头 → 401，越权按 404 处理（不泄露是否存在）。理由：这是 demo；不要把 demo header 当生产鉴权。
- **日期**：`YYYY-MM-DD` 字符串；「今天」可用 `?today=YYYY-MM-DD` 注入（默认 Asia/Shanghai 当天），以便确定性测试。
- **到期规则**：`days_left = valid_until - today`；`< 0` → expired；`0..30` → expiring_soon；`> 30` → valid。
- **document.type**：`certificate | medical | insurance`；未知 → 400。
- **错误体**：`{"error": {"code": "...", "message": "...", "fields": {...}}}`。
- **审计**：append-only `audit_log(user_id, action, target, at)`，不写完整 PII。

## Data Model

```sql
profile(user_id TEXT PK, display_name TEXT NOT NULL, home_city TEXT NOT NULL,
        emergency_contact TEXT, updated_at TEXT NOT NULL)
document(id INTEGER PK AUTOINCREMENT, user_id TEXT NOT NULL, type TEXT NOT NULL,
         title TEXT, issued_at TEXT, valid_until TEXT NOT NULL,
         detail_json TEXT)  -- 可选：{"distance":"full","finish_date":"2026-08-01"}
audit_log(id INTEGER PK AUTOINCREMENT, user_id TEXT, action TEXT NOT NULL,
          target TEXT, at TEXT NOT NULL)
```

## API

| Method | Path | 返回 |
|---|---|---|
| GET | `/api/profile` | profile + documents（带 expiry_status） |
| PUT | `/api/profile` | 更新最小档案 |
| GET/POST | `/api/documents`（POST 可加 `?today=`） | 列表 / 201 新建 |
| GET | `/api/documents/{id}` | v1，落实按 ID 读取和跨用户读取场景。沿用列表单项的字段，越权与不存在均返回 404 |
| DELETE | `/api/documents/{id}` | 204 + audit |
| GET | `/api/profile/export` | `{profile, documents, exported_at}` |
| DELETE | `/api/profile` | 清 profile + documents，写 audit |
| GET | `/healthz` | 200 |

### v1 示例与契约核对

沿用 `docs/API-contract.md` 第 1 节的字段。任务 4.4 的示例与测试对照保存在这里，冻结文件保持原样。演示身份以该文件第 9 节为准，任务 1.3 所引旧文件已不在仓库。

在已准备依赖的环境执行 `python -m app.seed`，再运行 `python -m uvicorn app.butler_api:app --host 127.0.0.1 --port 8000`。以下请求使用同一个演示身份。

```bash
base=http://127.0.0.1:8000
user='X-Demo-User: u01'
curl -sS -X PUT "$base/api/profile" -H "$user" -H 'Content-Type: application/json' \
  -d '{"display_name":"小周","home_city":"上海"}'
curl -sS "$base/api/documents?today=2027-05-12" -H "$user" -H 'Content-Type: application/json' \
  -d '{"type":"medical","issued_at":"2026-12-01","valid_until":"2027-06-01"}'
curl -sS "$base/api/profile/export?today=2027-05-12" -H "$user"
```

第二次请求返回 201，新增条目的 `days_left` 为 20，`expiry_status` 为 `expiring_soon`。第三次请求返回相同条目和导出时间。未提供签发日时保留 `issued_at: null`。档案和文档均标注 `simulated: true`。

| 操作 | `tests/test_profile.py` |
|---|---|
| GET、PUT /api/profile | `test_profile_round_trip`、`test_profile_required_fields` |
| GET、POST /api/documents | `test_document_round_trip`、`test_document_validation`、`test_expiry_offline` |
| GET、DELETE /api/documents/{id} | `test_user_isolation`、`test_audit_log` |
| GET /api/profile/export | `test_export_profile` |
| DELETE /api/profile | `test_delete_profile`、`test_audit_log` |
| GET /healthz | `test_health` |

## Risks / Trade-offs

- [Demo header 可伪造] → 仅绑 127.0.0.1；文档注明不是生产鉴权；进生产前换 JWT。
- [体检属敏感信息] → 只存摘要，不存原件；演示只用合成数据。
- [日期时区] → 统一用 Asia/Shanghai 的日期字符串，不接受时间戳。

## Migration Plan

全新表；无旧数据迁移。需要重置时删除 `data/butler.db`。

## Open Questions

无。`/api/profile` 输出字段的最终 schema 以本文件与 spec 为准；如需改 schema 先在 change 里提。
