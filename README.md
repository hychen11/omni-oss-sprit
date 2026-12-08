# omni-oss-sprint：入门 sglang-omni 开源（12 月冲刺）

**周期**：2026-12-07（周一）→ 2026-12-31（周四），共 25 天
**时间预算**：工作日 4h × 19 = 76h，周末 8h × 6 = 48h，**合计 124h**（前两周 72h + 12/21–12/31 的 52h）

## 并行线

| 线 | 占比 | 谁做 | 目标 |
|---|---|---|---|
| 🅰 **主线：sglang-omni 开源** | ~44%（≈55h） | 👤 自己 | （第 20、21 章已于 12/06 读完）追完一个请求 → 在 5090 上跑通 → 前两周提出 2 个 PR（含 MPS benchmark）→ 12 月底累计 3–4 个 omni 贡献 + 1 篇 blog |
| 🅱 **zero-sglang 核心架构 → upstream SGLang** | ~29%（≈35.5h） | 👤 只写核心，🤖 agent 写其余 | 👤 S7a radix tree + S7b 结对集成（前两周，Part A 完成）→ W3 起对照 upstream radix / scheduler / HiCache、S7c-2 驱逐策略、搭 SGLang dev env、**12/27 提第一个 upstream `[Test] mem_cache` PR**；🤖 S1–S12、测试、实验 X1–X4 按 [ROADMAP](../zero-sglang/ROADMAP.md) 推进 |
| 🅲 **mini-sglang 学习** | ~6%（≈8h，集中在 W1） | 👤 自己 | 你写过 nano-vllm 类引擎、没写过 mini-sglang。W1 前 4 天系统读 mini-sglang，只盯它和 nano-vllm 不同的五处：多进程 + ZMQ、radix tree、chunked prefill、overlap scheduling、attention backend。这正好补上 omni 复用 SGLang 那部分的前置知识，radix 部分直接服务 S7a。差异记进 `notes/nano-vllm-vs-mini-sglang.md` |
| 📚 **CS336**（低权重） | ~8%（≈10h） | 👤 自己 | 前两周看完 Lec 12–17（每讲约 1h，记进 `CS336/note.md`）+ AS2 收尾；12/23 起做 AS5（SFT → GRPO，剩余部分进 1 月）。落后时第一个砍 |
| 📖 **基模技术报告 / RL 实践**（低权重） | ~4%（≈4.5h） | 👤 自己 | kokolerk 的 RL 轨迹阅读博客、Qwen3-Omni 技术报告、MiniMax-M1（CISPO）、MiniMax-M3（Sparse Attention）、Qwen4 博客 / 技术报告。要点记进 `notes/foundation-models.md`。落后时和 📚 一起砍 |
| 🤖 agent 检查 + 复盘 | ~9%（≈11h） | 👤 review | 必要时 0.5–1h 看 agent 产出 |

**并行原则**：agent 的工作（zero-sglang S1–S6、测试、实验）在你读 omni / 写 radix 的同时后台跑；你只 review 与 radix 相关的接口（`base_prefix_cache.py`、allocator、`Req` 字段），并用刚读的 mini-sglang 当 review 参照。

## 本地仓库

| 仓库 | 路径 |
|---|---|
| sglang-omni | `~/Desktop/sglang-omni` |
| mini-sglang（~8k 行 Python） | `~/Desktop/mini-sglang` |
| zero-sglang | `~/Desktop/zero-sglang`（ROADMAP、`sglang-omni-learning/docs/` 阅读笔记已有） |
| SGLang upstream | `~/Desktop/sglang` |
| 教程（已读完，备查） | https://wilsonzheng0327.github.io/learning-sglang/ |
| CS336 | `~/Desktop/CS336`（讲义 + 笔记，已到 Lec 11）、`~/Desktop/CS336_AS2` |

## 里程碑

| 时间点 | 验收 |
|---|---|
| W1 周二 | mini-sglang 进程拓扑和 scheduler 主循环读完；omni 阅读开始 |
| W1 周四 | mini-sglang 五处差异读完（radix、chunked prefill、overlap 等） |
| W1 周五 | 能不看资料回答 [三个自测题](PLAN.md#自测题)；omni 一个请求从 `openai_api` → coordinator → stage → `OmniScheduler` → decode 全路径能画出来；选好 2–3 个候选 issue，在 Slack 打过招呼 |
| W1 周日 | omni 在本机 GPU 跑通（见下方 GPU 注意）；**第 1 个 PR 提出**；S7a 红色测试全绿（含 page_size=4、checkpoint、fuzz） |
| W2 周五 | 第 1 个 PR 合入或回完 review；第 2 个贡献（benchmark/测试）有数据 |
| W2 周日 | 第 2 个 PR/issue 带数据提出；zero-sglang **Part A 完成**（radix 开/关输出一致、共享前缀 prefill token ↓≥90%、无 KV 泄漏）；中期复盘 |
| W3 周六 12/26 | **omni 第 3 个 PR 提出**；blog 已发布 |
| W3 周日 12/27 | **第一个 upstream SGLang PR 提出**（`[Test] mem_cache`）；🤖 S8–S11 有进展，X2–X4 有报告 |
| 12/31 | 贡献清单整理进简历 / 作品集；整月复盘 + 1 月计划 |

## 风险

- **GPU**：Qwen3-Omni thinker 权重约 61GB，本机 5090（32GB）+ 4060（8GB）装不下完整模型。W1 周六先确认 omni 仓库里能在 32GB 上跑的模型（较小的 TTS 模型、或量化/较小的 omni 模型）；Qwen3-Omni 的完整 pipeline 只读代码 + 借云 GPU 跑。
- **S6 可能滑到 W2 初**（ROADMAP 已标注），不影响 S7b；**S10 overlap / S12 TP 可能滑到 1 月**，未经 review 不合入。
- **12/24–12/25 圣诞**：这两天的 4h 可以挪到周末。
- **接口漂移**：`base_prefix_cache.py` / FakeAllocator / `Req` 只能单独 PR 修改。
- 每天的计划是上限不是下限：主线（🅰）优先，落后时先砍 📚 和 📖，再砍 W2 的 🅲，再压缩 S7c；W1 的 mini-sglang 阅读是读 omni 的前置，不要砍。

## 文件

- [PLAN.md](PLAN.md)：逐日计划（每日通知从这里读当天任务）
- [log/](log/)：每日 5 分钟日志，命名 `2026-12-07.md`
- [prs.md](prs.md)：issue / PR 追踪
- [notes/nano-vllm-vs-mini-sglang.md](notes/nano-vllm-vs-mini-sglang.md)：🅲 的差异笔记
- [notes/foundation-models.md](notes/foundation-models.md)：📖 的阅读清单和笔记
