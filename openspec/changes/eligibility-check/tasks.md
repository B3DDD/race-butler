# Tasks

## 1. 前置：document.detail

- [ ] 1.1 在 F01 的 `document` 表加可选 `detail_json`（distance/finish_date），GET/POST 支持 detail 对象；验证：创建带 detail 的证书 201 并读回
- [ ] 1.2 在 spec/设计记录里注明 detail 的意义；验证：README 链接

## 2. 规则数据结构

- [ ] 2.1 给 mock race 数据加 `eligibility_rules`（至少 3 场：全马证书、半马证书、体检）；验证：`GET /api/races/{id}` 返回 rules 带 source/as_of
- [ ] 2.2 实现规则解析与校验（非法 schema → 不通过并注明）；验证：单元测试

## 3. 判定

- [ ] 3.1 实现证书窗口判断（today − within_months，count 次 distance）；验证：全马 24 个月内通过、过期不通过
- [ ] 3.2 实现体检有效期判断（valid_until >= today）；验证：过期 → ineligible
- [ ] 3.3 三态合并（全过 eligible / 任一不过 ineligible / 缺资料 unknown）+ reasons；验证：三个场景 test
- [ ] 3.4 实现 `GET /api/eligibility`（单场/赛季列表）；验证：返回含 rules_checked 与 evidence

## 4. 文档与验证

- [ ] 4.1 更新 `docs/API-contract.md`（eligibility）；验证：字段对照
- [ ] 4.2 `pytest -q tests/test_eligibility.py` 全绿；模型不可用时仍 200
- [ ] 4.3 `openspec validate eligibility-check --strict`；完成后 archive
