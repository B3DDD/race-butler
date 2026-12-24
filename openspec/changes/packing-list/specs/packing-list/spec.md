## Purpose

把赛事组别的强装要求变成一份按「身上 / 包里 / 存包 / 换装点」分区的可勾选清单；强装改了要能看出来，已经有的和还要买的要分清，不漏一件。

## ADDED Requirements

### Requirement: 四区清单生成

系统 SHALL 根据 race 的 gear_required（每条含 name、zone ∈ {on_body, in_bag, drop_bag, change_bag}、required）为当前 user_id 的赛事生成 checklist；没有 gear 数据时返回空列表并带 message。

#### Scenario: 生成清单

- **WHEN** GET /api/packing?race_id=run-2026-hangzhou
- **THEN** 每项含 id、name、zone、required、state、change_flag

### Requirement: 状态保存

POST /api/packing/{item_id}/state {"state":"owned|to_buy|packed"} SHALL 保存该 user 的状态；GET 返回；只能改自己的。

#### Scenario: 标记已装

- **WHEN** user-1 把 item 设为 packed
- **THEN** GET 列表中该 item state="packed"，并出现在 packed 计数中

### Requirement: 变更标记

当强装清单在相邻公告版本有增删时，系统 SHALL 把新增项标 change_flag="new"、移除项标 change_flag="removed" 且不进入进度分母；已存在项不变。

#### Scenario: 新增强装

- **WHEN** v2 新增 "headlamp" zone=in_bag
- **THEN** GET /api/packing 含 headlamp 且 change_flag="new"

### Requirement: 进度汇总

GET /api/packing SHALL 给出 total、packed、to_buy 与 missing；进度 MUST 以 required 项为分母，不把可选或 removed 项算进去。

#### Scenario: 进度计算

- **WHEN** 3 个 required 中 1 个 packed、1 个 to_buy、1 个未填
- **THEN** total=3、packed=1、to_buy=1、missing=1

### Requirement: 不靠模型补齐

清单项 MUST 来自赛事数据或规则模板；没有数据时 SHOULD 说明「该赛事的强装数据未录入」，不得编造。系统 MUST NOT 调用 LLM 生成强装项。

#### Scenario: 没数据

- **WHEN** race 无 gear_required
- **THEN** 返回空清单与 message，而不是猜测条目
