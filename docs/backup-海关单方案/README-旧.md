# 27 · SGLang 黑客松（Build on SGLang，2027-01）

> 赛事：<https://zero-to-sglang.datawhale.cc/ch/hackathon/> ｜ 报名 12/12–**1/4** ｜ 比赛 **1/11–1/15**（7 天）｜ 每队 1×AMD W7900D 48GB
> 本项目是**赛题 + 学习路径 + 可运行骨架**，不是最终作品。开赛前用 `--mock` 跑通逻辑，开赛后接真模型。

## 一、赛题一页纸

| 项 | 内容 |
|---|---|
| 主线（85%） | 用自建 SGLang 服务做 **Agent / 垂类应用**；评分 = 用户价值 35 + 完成度 30 + 创意 20 |
| 支线（15%，可选） | 改框架/内核做**推理优化**；按 benchmark 计分，掉精度 2 点扣一半、5 点扣完 |
| 作品形式 | 断网可跑的**一键启动脚本** + 代码 + 90 秒视频 + 说明文档 |
| 硬约束 | 离线评测、**不得调外部 API**、1/15 24:00 **实例清空并释放** |
| 我的选题 | **单证批量审单 Agent**（复用到 P1 的合成单证；结构化输出 + 规则校验 + 批量并发 + 前缀缓存） |

详细方案：[docs/项目方案-单证批量审单.md](docs/项目方案-单证批量审单.md) ｜ 评分对照：[README 第二节](#二评分对照)

## 二、评分对照

| 评分 | 证据（本项目里） |
|---|---|
| 用户价值 35 | `docs/项目方案`：200 票/天、复核只看 10–20% |
| 完成度 30 | `app/review.py` 全链路；`--mock` 可回归；`deploy/start.sh` 一键起 |
| 创意 20 | **JSON Schema 约束解码** + **确定性规则引擎** + **批量并发**（赛题点名的三种方向） |
| 推理优化 15 | `bench/prefix_bench.py` 对比 radix cache 开/关；`deploy/Dockerfile` 写 digest（方向二才需要） |

## 三、快速开始（先离线验证逻辑）

```powershell
# 1) 从 P1 合成单证生成 60 份案例（已生成 data/cases.jsonl，可重跑）
python scripts/build_cases.py

# 2) mock 模式跑通：抽取→规则→汇总（不依赖 GPU/模型）
python app/review.py --mock --data data/cases.jsonl --out reports/review.jsonl

# 3) 看结果
type reports\summary.json

# 4) 规则引擎自检：造 3 份错单（算术不一致 / 缺 HS / 净重>毛重），确认会被拦
python scripts/make_bad_cases.py
python app/review.py --mock --data data/cases_bad.jsonl --out reports/review_bad.jsonl
```

**已验收**（2026-12-14，mock 模式）：

```
python scripts/build_cases.py        → 生成 60 份 → data/cases.jsonl
python app/review.py --mock ...      → {"n":60,"status":{"ok":60},"field_exact_match":"60/60"}
python scripts/make_bad_cases.py     → 3 份坏样例
python app/review.py --mock ...bad   → {"n":3,"status":{"reject":3},"issue_codes":{"ARITH":1,"MISSING_FIELD":1,"WEIGHT":1}}
```

开赛后（AMD 实例上）：

```bash
bash deploy/start.sh        # 起 SGLang + 跑 60 票批处理（先把模型路径和镜像改成官方的）
```

## 四、目录

```
27_SGLang黑客松/
├── README.md                       ← 本文件
├── 学习路径.md                      ← zero-to-sglang 章节 → 比赛时间轴 → 验收
├── app/review.py                   ← 抽取（mock | SGLang）+ 规则校验 + 汇总
├── scripts/build_cases.py          ← 从 P1 生成 cases.jsonl
├── scripts/make_bad_cases.py       ← 造 3 份错单，验证规则引擎
├── scripts/stub_server.py          ← 本地 OpenAI 兼容桩（验证非 mock 请求路径；不是模型）
├── data/cases.jsonl                ← 60 份合成单证（已生成）
├── data/cases_bad.jsonl            ← 3 份注入错误的单证
├── bench/prefix_bench.py           ← 方向二：前缀缓存开/关压测
├── bench/prefix.txt                ← 共用长系统前缀（固定审单规则）
├── deploy/start.sh                 ← 一键启动（赛期用）
├── deploy/Dockerfile               ← 方向二：统一镜像 @digest（开赛填）
├── deploy/docker-compose.yml / .env.example / README.md
├── docs/项目方案-单证批量审单.md
├── docs/90秒视频分镜.md
├── docs/赛前计划-1217到0110.md      ← 25 天逐周安排 + 创意点子池
└── docs/既往比赛与获奖项目.md
```

## 五、往届与脑洞

查不到「Build on SGLang」往届（**首届**，12/12 才开放报名）。可参考 **SOAR 2026**（冠军"香草小张"：NVFP4 量化 + 推测解码；"智算一队"：分层精度 KV Cache；"FlashSALA"：Marlin GEMM 调优）和 **FlagOS S2**（冠军 c2flow：211 道 SGLang 算子题攻克 114）。详细名单 + 可搬的做法：[docs/既往比赛与获奖项目.md](docs/既往比赛与获奖项目.md)。

## 六、还没做的（开赛前的空）

- [ ] 组队 3–5 人（**1/4 截止**，之后锁队）；全员注册 **ADP** 并填 ADP ID
- [ ] 魔搭报名：<https://modelscope.cn/events/451>；进企业微信群改昵称
- [ ] 用本地 4060 跑通 Part 0 小模型服务（赛前只练接口，35B 靠 48GB 卡）
- [ ] 开赛当天：填模型路径、统一镜像 digest、启动参数；通读 `deploy/README.md`

## 七、声明

- `data/cases.jsonl` 来自 P1 的**合成**单证，不含真实客户数据；
- 所有 benchmark 表格当前为占位（标 `待测`），**没有实测数字之前不要对外说结果**；
- `deploy/` 里的镜像名/模型路径是占位，**以赛事官方** 1/4–1/11 的通知为准。
