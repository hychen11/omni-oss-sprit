# 逐日计划（2026-12-07 → 2026-12-31）

标记：🅰 sglang-omni 主线 · 🅱 zero-sglang（👤 自己写的核心）· 🅲 mini-sglang 学习 · 📚 CS336（低权重）· 📖 基模技术报告 / RL 实践（低权重）· 🤖 agent 后台任务（你只做检查/review）

learning-sglang 第 20、21 章已于 12/06 读完，本计划不再包含教程阅读。

**🅲 的读法**：你写过 nano-vllm 类引擎，所以 paged KV、continuous batching、hash 式 prefix cache、CUDA graph、TP 的基本形态都会。mini-sglang 不必逐行读，而是带着"它和我的 nano-vllm 哪里不一样、为什么"去读。重点是 nano-vllm 里没有的东西：
1. 多进程架构：HTTP server / tokenizer / scheduler / detokenizer 分进程，用 ZMQ 传消息（nano-vllm 是单进程 `LLMEngine`）
2. Radix tree 前缀缓存（nano-vllm 是按 block hash 复用）
3. Chunked prefill
4. Overlap scheduling（CPU 调度与 GPU 计算重叠）
5. 可插拔的 attention backend（FlashInfer / FlashAttention）

每读一处，在 `notes/nano-vllm-vs-mini-sglang.md` 记一行：差异 → 它为什么这么做。

**📚 CS336 的读法**：笔记已到 Lec 11，AS2 做到 optimizer state sharding。前两周看完 Lec 12–17（`~/Desktop/CS336/lecture/`），每讲约 1h，看完在 `CS336/note.md` 记要点；外加 AS2 收尾。12/23 起开始 AS5（alignment：SFT → GRPO，和 agentic RL 方向对口）。落后时 📚 第一个砍。

**📖 基模技术报告 / RL 实践（低权重，约 4.5h）**：读完在 `notes/foundation-models.md` 记要点，重点看和你方向相关的部分（推理系统、长上下文 attention、RL post-training）：
- RL 轨迹阅读：<https://kokolerk.github.io/blog/rl-trajectory-audit/>（约 20 分钟；系列第 1 篇，后续出了再补）
- Qwen3-Omni Technical Report（arXiv 2509.17765）：Thinker–Talker 架构和流式 code2wav，直接服务 omni 主线
- MiniMax-M1（arXiv 2506.13585）：lightning attention 混合架构 + CISPO RL 算法
- MiniMax-M3 / MiniMax Sparse Attention（arXiv 2606.13392，读前在 arXiv 核实）
- Qwen4：12/03 已开源 Qwen4-35B-A3B，目前只找到博客和 model card，没找到技术报告；先读博客，报告出了再补

每天结束花 5 分钟写 `log/<日期>.md`：做完了什么、卡在哪、明天第一件事。

---

## Week 1：补 SGLang 架构 + 读懂 omni + 跑通 + 第一个 PR

### 2026-12-07 周一（4h）
- [ ] 🅲 2h mini-sglang 总览：README/docs → 入口与进程拓扑（server → tokenizer → scheduler → detokenizer，ZMQ 消息结构），对照 nano-vllm 的单进程 `LLMEngine`
- [ ] 🅱 0.5h 浏览 z2s 第 8 章 RadixAttention
- [ ] 🤖 0.5h 检查 S0 交付（接口 + 红色测试），派发 agent：S1 Qwen3 forward、S3 HTTP server、S4 scheduler（dummy model）
- [ ] 📚 1h CS336 Lec 12

### 2026-12-08 周二（4h）
- [ ] 🅰 1h omni 阅读顺序 1–3（`zero-sglang/sglang-omni-learning/docs/reading_roadmap.md`）：`models/qwen3_omni/config.py` → `serve/openai_api.py` → `client/client.py`
- [ ] 🅲 1h mini-sglang `scheduler/`：主循环、prefill/decode batch 怎么组，对照 nano-vllm 的 `Scheduler.schedule()`
- [ ] 🅱 2h 先花 0.5h 读 upstream `srt/mem_cache/radix_cache.py`、`base_prefix_cache.py`，然后开始 S7a：`page_size=1` 的 `match_prefix` / `insert`（对着红灯）

### 2026-12-09 周三（4h）
- [ ] 🅰 1.5h 阅读顺序 4–6：`pipeline/coordinator.py` → `pipeline/stage/runtime.py` → `simple_scheduler` / `streaming_detokenizer`
- [ ] 🅲 1h mini-sglang `kvcache/radix_cache.py`、`kvcache/base.py`、`scheduler/cache.py`：radix tree 和你 nano-vllm 的 block hash 复用有什么不同（直接服务 S7a）
- [ ] 🅱 1.5h S7a：`_split_node`、`inc_lock_ref` / `dec_lock_ref`

### 2026-12-10 周四（4h）
- [ ] 🅰 1.5h 阅读顺序 7–9：`omni_scheduler.py`（SGLang 嵌入点）→ `model_runner/base.py` + `thinker_model_runner.py` → `request_builders.py`
- [ ] 🅲 0.5h mini-sglang chunked prefill（`scheduler/prefill.py`）+ overlap scheduling
- [ ] 🅱 1h S7a：`evict`（LRU）、`evictable_size` / `protected_size`，page_size=1 测试全绿
- [ ] 📚 1h CS336 Lec 13

### 2026-12-11 周五（4h）
- [ ] 🅰 1.5h 阅读顺序 10（speech：talker_scheduler、talker_model_runner、code2wav_scheduler、comm/router）；画出完整请求路径图存进 log
- [ ] 🅰 1h 看 Roadmap issue #985、`good first issue`、近期 PR；挑 2–3 个候选写进 `prs.md`；Slack 打招呼/认领前询问
- [ ] 🅲 0.5h 不看资料答 [自测题](#自测题)；答不上的周六补
- [ ] 🅱 1h S7a：开始 page_size>1（`RadixKey.page_aligned` / `child_key`）

### 2026-12-12 周六（8h）
- [ ] 🅰 3.5h 在 5090 上装 sglang-omni，先确认能放进 32GB 的模型；按 cookbook 跑通并记录数字；做 reading_roadmap 里的 debug exercise（stream_done 顺序）。**所有踩坑写进 `prs.md` 候选**
- [ ] 🅱 3h S7a：page_size>1 + `checkpoint` + fuzz 1000 轮 → 全绿（没完成的话 W2 周一补）
- [ ] 🅲 1h mini-sglang attention backend、CUDA graph、TP，对照你 nano-vllm 的实现；顺手 review 🤖 S2/S4/S5 进度和与 radix 相关的接口（PrefillAdder、`allocator.free`、`Req` 字段）
- [ ] 0.5h 周复盘（log）

### 2026-12-13 周日（8h）
- [ ] 🅰 4h **第 1 个 PR**：从周六踩坑或候选里挑最小的（bug fix / 测试 / 文档 / benchmark 脚本），本地测试通过后提出
- [ ] 📖 0.5h RL 轨迹阅读博客（kokolerk）
- [ ] 🅲 1h 整理 `notes/nano-vllm-vs-mini-sglang.md`：五个重点差异各写清"为什么"，再补上 SGLang upstream 比 mini-sglang 多出的部分（omni 复用的就是 upstream）
- [ ] 📚 1h CS336 Lec 14
- [ ] 🤖 1h 验收 W1：单请求与 32 请求 batch 输出与 HF 一致、`python -m zsgl` 可服务；S6 是否滑到 W2
- [ ] 0.5h 调整 W2 计划

---

## Week 2：回 review + 有分量的贡献 + Part A 完成

### 2026-12-14 周一（4h）
- [ ] 🅰 1.5h 回 PR#1 review / CI；再看一遍候选 issue
- [ ] 🅱 2h S7b 结对：radix 接入 `PrefillAdder`（match_prefix → prefix_indices → inc_lock_ref；不够时 evict 重试）；你只修树本身的 bug。S7a 有遗留先补
- [ ] 📚 0.5h CS336 AS2 收尾：optimizer state sharding 补测试，跑 `test_and_make_submission.sh`

### 2026-12-15 周二（4h）
- [ ] 📖 1h Qwen3-Omni Technical Report：Thinker–Talker、流式 code2wav 两节
- [ ] 🅰 1h omni 流式 vocoder / code2wav 代码深入（结合第 20 章和刚读的报告）；确定第 2 个贡献方向，首选：**第 19 章的 NVIDIA MPS 多 stage 共卡 benchmark**（原资料无实测数据）
- [ ] 🅱 1.5h S7b debug：`release_kv_cache`、abort 路径
- [ ] 🤖 0.5h review agent 胶水代码

### 2026-12-16 周三（4h）
- [ ] 🅰 2h 第 2 个贡献：写实验设计（模型、workload、MPS on/off、指标 TTFT/吞吐/显存），在 Slack/issue 里确认方向
- [ ] 🅱 1.5h S7c-1：page_size>1 端到端（残页处理）
- [ ] 🤖 0.5h 检查实验 X1（radix 消融）进度

### 2026-12-17 周四（4h）
- [ ] 🅰 2h 第 2 个贡献：写 benchmark 脚本
- [ ] 🅲 1h upstream `managers/scheduler.py`、`schedule_policy.py` vs mini-sglang scheduler 对照
- [ ] 📚 1h CS336 Lec 15

### 2026-12-18 周五（4h）
- [ ] 🅰 2h 第 2 个贡献：小规模跑通、修脚本
- [ ] 🅱 1h S7 验收：64 请求共享 1k system prompt，radix 开/关 greedy 输出一致、prefill token ↓≥90%
- [ ] 🤖 1h review X1 报告、S6 补完、S8/S11 起步

### 2026-12-19 周六（8h）
- [ ] 🅰 4h 正式跑 benchmark（MPS on/off 及多组配置），整理结果表和图
- [ ] 🅱 2h Part A 收尾：压测（abort + chunked prefill + page_size∈{1,16}）无 KV 泄漏
- [ ] 🅰 1h 写 blog / 笔记草稿（benchmark 结论 + omni 架构理解）
- [ ] 📚 1h CS336 Lec 16

### 2026-12-20 周日（8h）
- [ ] 🅰 3h **第 2 个 PR/issue** 带数据提出；跟进 PR#1
- [ ] 🅱 2h 能口述 SGLang 请求路径：`TokenizerManager` → `Scheduler.run_batch` → `RadixCache.match_prefix / checkpoint / release_kv_cache`（Part A 完成判定最后一条）
- [ ] 🅱 1h zero-sglang README、架构图、benchmark 整理成作品集
- [ ] 📚 1h CS336 Lec 17
- [ ] 1h 两周中期复盘；按实际进度微调下面 W3–W4 的安排

---

## Week 3（12/21–12/27）：upstream SGLang 起步 + omni 第 3 个 PR

对应 zero-sglang ROADMAP 的 W3：🤖 做 S8 → S9 → S10、S11 → S12 和实验 X2–X4；👤 读 upstream radix / scheduler / HiCache，搭 SGLang dev env，选第一个 mem_cache / radix 方向的 upstream 贡献。12/24–12/25 是圣诞，可按实际情况挪到周末。

### 2026-12-21 周一（4h）
- [ ] 🅰 2h 跟进 PR#1 / PR#2 的 review；把 MPS benchmark 的补充数据回到 issue / PR 讨论里
- [ ] 🅱 1.5h 逐函数对照 upstream `srt/mem_cache/radix_cache.py` 和自己的 S7a，记下差异
- [ ] 🤖 0.5h 派发 S8 attention backend、S11 多进程；启动实验 X2

### 2026-12-22 周二（4h）
- [ ] 🅰 2h 选第 3 个 omni 贡献（Roadmap issue #985 里稍大一点的项，比如模型支持、realtime、测试覆盖），读相关代码
- [ ] 🅱 1.5h 搭 SGLang upstream dev env（zero-sglang ROADMAP "Path to SGLang contribution" 第 1–2 节），跑通 `test/registered/unit/mem_cache/`
- [ ] 📖 0.5h Qwen4 博客 + Qwen4-35B-A3B model card（linear + sparse 混合 attention、1M 上下文）

### 2026-12-23 周三（4h）
- [ ] 🅰 2h 第 3 个贡献：实现
- [ ] 🅱 1h upstream `managers/scheduler.py::event_loop_overlap`、`overlap_utils.py`，对照 mini-sglang 的 overlap scheduling
- [ ] 📚 1h CS336 AS5 handout 通读（SFT、GRPO 部分）

### 2026-12-24 周四（4h）
- [ ] 🅰 2h 第 3 个贡献：实现 + 测试
- [ ] 🅱 1.5h S7c-2 驱逐策略变体：抽出 `EvictionStrategy.get_priority(node)`，实现 LRU / LFU / FIFO / Priority
- [ ] 🤖 0.5h review S8（5090 / SM120 上各后端是否可用）/ S11

### 2026-12-25 周五（4h）
- [ ] 🅰 2h blog 定稿并发布（MPS benchmark + omni 架构理解）
- [ ] 🅱 1h 读 upstream `mem_cache/unified_radix_cache.py`（HiCache：`load_back`、`write_backup_storage`）
- [ ] 📖 1h MiniMax-M1 报告：lightning attention 混合架构 + CISPO（和 AS5 的 GRPO 对照着读）

### 2026-12-26 周六（8h）
- [ ] 🅰 4h **第 3 个 PR** 提出
- [ ] 🅱 2h 选定第一个 SGLang upstream 贡献（zero-sglang ROADMAP 第 5 节方向 2：radix / prefix cache），先写测试复现
- [ ] 📚 1.5h CS336 AS5：SFT 部分开工
- [ ] 0.5h 周复盘

### 2026-12-27 周日（8h）
- [ ] 🅰 3h 跟进三个 omni PR 的 review；review 一两个别人的 omni PR，在社区里混个脸熟
- [ ] 🅱 3h **第一个 SGLang upstream PR**：`[Test] mem_cache: ...`（page_size>1 key 对齐、lock_ref 平衡、evict 只动叶子之类的边界测试）
- [ ] 🤖 1.5h W3 验收：S8–S11 进度，X2–X4 报告
- [ ] 0.5h 调整最后 4 天计划

---

## 收尾（12/28–12/31）

### 2026-12-28 周一（4h）
- [ ] 🅰 2h 选第 4 个 omni 贡献，或继续推进还没合入的 PR
- [ ] 🅱 1.5h upstream PR 回 review / CI（新贡献者需请 reviewer 打 `run-ci` label）
- [ ] 🤖 0.5h review S10 overlap / S12 TP（未经 review 不合入）

### 2026-12-29 周二（4h）
- [ ] 🅰 2h 第 4 个贡献
- [ ] 🅱 1h 可选 S7c-3 HiCache 读穿（host 层）；或结合 X2 数据看 upstream `evict_policy.py` 有没有可改进的点
- [ ] 📚 1h CS336 AS5：GRPO 部分阅读

### 2026-12-30 周三（4h）
- [ ] 🅰 2h 第 4 个贡献 / 第二篇 blog 草稿
- [ ] 🅱 1h zero-sglang 整理：README、Part B 进度、benchmark 结果
- [ ] 📖 1h MiniMax-M3 / MiniMax Sparse Attention 报告（对照 upstream SGLang 对稀疏 / 线性 attention 的支持）

### 2026-12-31 周四（4h）
- [ ] 🅰 1.5h 整理贡献清单（PR 链接、合入状态、review 往来），写进简历 / 作品集
- [ ] 🅱 0.5h 更新 zero-sglang ROADMAP 打勾状态
- [ ] 📖 0.5h Qwen4 技术报告（若已发布；否则读 Qwen3.5-Omni Technical Report，arXiv 2604.15804 的摘要和架构节）
- [ ] 1.5h 整月复盘 + 制定 1 月计划（omni 下一步方向、upstream SGLang 第二个 PR、AS5 剩余部分、📖 后续报告）

---

## 自测题

周五不看资料作答：
1. 一个请求从 HTTP 进来到 token 流式返回，经过哪些进程和组件？（nano-vllm 没有这部分，靠周一的 mini-sglang 阅读补）
2. radix cache 命中时，scheduler 怎么少做 prefill？和 nano-vllm 的 block hash 复用比有什么不同？
3. omni 里一个 stage 和 SGLang scheduler 是什么关系，stage 之间传的是什么？
