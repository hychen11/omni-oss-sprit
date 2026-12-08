# nano-vllm（我写过的）vs mini-sglang

每读一处记一行。W1 周日整理成完整版。

| 方面 | 我的 nano-vllm | mini-sglang | 为什么这么做 |
|---|---|---|---|
| 进程架构 | 单进程 `LLMEngine` | server / tokenizer / scheduler / detokenizer 分进程，ZMQ | |
| 前缀缓存 | block hash 复用 | radix tree | |
| Prefill | 整段 prefill | chunked prefill | |
| 调度与计算 | 串行 | overlap scheduling | |
| Attention | | 可插拔 backend（FlashInfer / FA） | |
| CUDA graph | | | |
| TP | | | |

## SGLang upstream 比 mini-sglang 多出的（omni 复用的部分）

-
