# Tasks

## 1. 清单生成

- [ ] 1.1 给 mock race 数据加 `gear_required`（至少 2 场，含 zone/required）；验证：JSON 字段存在
- [ ] 1.2 实现 `GET /api/packing?race_id=`：四区枚举、无 gear 的 message；验证：有/无数据的两个测试
- [ ] 1.3 固定 item_id（如 headlamp）派生；验证：同 race 重复请求 id 稳定

## 2. 状态

- [ ] 2.1 建 `packing_state` 表并实现 POST state（owned/to_buy/packed）；验证：状态持久化读回
- [ ] 2.2 user 隔离与非法 state 400；验证：pytest
- [ ] 2.3 进度 summary（total/packed/to_buy/missing，仅 required 非 removed）；验证：3+1+1 计数测试

## 3. 变更标记

- [ ] 3.1 通过 change-watch 的 gear diff 标 new/removed；验证：新增 headlamp 测试
- [ ] 3.2 removed 不计入 total；验证：测试

## 4. 文档与验证

- [ ] 4.1 更新 `docs/API-contract.md`（packing）；验证：路径对照
- [ ] 4.2 `pytest -q tests/test_packing.py` 全绿
- [ ] 4.3 `openspec validate packing-list --strict`；完成后 archive
