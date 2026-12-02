# AAR 实例报告：API 契约证据线（120 条逐调用记录）

> 格式：按 XuanJi-ISA #861《The After-Action Report》八原语组织，作为该论文的实例附件。
> 关联：#1781（原始报告）、#1801（社区汇总接口提案）、XuanJi-ISA #861/#973 评论。
> 数据：公开脱敏记录（不含 prompt/输出原文、密钥、内部路径）。

## 0. 数据来源与可核对性

| 文件 | 记录数/内容 | SHA256（本地副本）|
|---|---|---|
| api_protocol_records.sanitized.jsonl | 120 条逐调用记录 | `86f320df452d123fbd99b6482152cc53…` |
| failures.csv | 8 条失败调用 | `7e979c5340ec2eb75ff74b3526763786…` |
| summary.json | 聚合结果（calls_total=120）| `2b78bfa18a31e51d88a415eb1ca157c8…` |

公开仓库：https://github.com/yin-kang83/streaming-early-stop-demo/tree/main/evidence/api-compatibility
报告 DOI：https://doi.org/10.5281/zenodo.24269158

## 1. 结构化事件日志（AAR 4.1）

每条记录字段（机器可读 JSONL）：`protocol, requested_model, returned_model, dataset, problem_id, prompt_sha256, reference_answer_sha256, success, error_class, text_chars, final_answer_parsable, final_answer_sha256, answer_status, usage{input,output}, finish_reason, latency_s, first_token_s, stream_events, stream_terminator, sse_format, parse_errors, created`。

覆盖：3 种协议 × 40 题 = 120 次调用；数据集为 GSM8K / MATH-Hendrycks。

## 2. 触发计数（AAR 4.2）

| 协议 | 调用 | 成功 | 失败 | 失败类 | 空文本 | 无终止符 | 延迟 p50/p90 (s) | 首 token p50 (s) | 事件均值 |
|---|---|---|---|---|---|---|---|---|---|
| anthropic | 40 | 37 | 3 | {'OK': 37, 'EMPTY_TEXT': 3} | 3 | 0 | 3.809 / 11.307 | 3.246 | 889.8 |
| chat | 40 | 40 | 0 | {'OK': 40} | 0 | 0 | 1.245 / 1.696 | 0.675 | 140.9 |
| responses | 40 | 35 | 5 | {'OK': 35, 'EMPTY_TEXT': 4, 'STREAM_INCOMPLETE': 1} | 4 | 5 | 3.979 / 10.8 | 3.192 | 842.5 |

> 分母口径：每协议 40 次；失败率 = 失败数/40。

## 3. 不变量检查（AAR 4.3）

| 不变量 | 违反数 |
|---|---|
| I1 | 0 |
| I2 | 0 |
| I3 | 3 |
| I4 | 5 |
| I5 | 0 |

违反明细（最多 12 条）：

- `anthropic/math-hendrycks:mirror-full-12500:10488`：I3 max_tokens 截断且文本为空
- `responses/math-hendrycks:mirror-full-12500:65`：I4 usage 全零（协议元数据异常）
- `responses/math-hendrycks:mirror-full-12500:7487`：I4 usage 全零（协议元数据异常）
- `responses/math-hendrycks:mirror-full-12500:8824`：I4 usage 全零（协议元数据异常）
- `responses/math-hendrycks:mirror-full-12500:9582`：I4 usage 全零（协议元数据异常）
- `responses/math-hendrycks:mirror-full-12500:3373`：I4 usage 全零（协议元数据异常）
- `anthropic/math-hendrycks:mirror-full-12500:3373`：I3 max_tokens 截断且文本为空
- `anthropic/math-hendrycks:mirror-full-12500:2809`：I3 max_tokens 截断且文本为空

## 4. 异常检测（AAR 4.4）

- 空文本：Responses 的 EMPTY_TEXT（4 条）与 STREAM_INCOMPLETE（1 条，文本 138 字符但答案不可解析）；
- 截断异常：Anthropic 3 条 `finish_reason=max_tokens`、`output_tokens=2000`、可见文本 0；
- 元数据异常：Responses 的 usage 全零（I4），说明协议层 usage 语义未填充；
- 解析异常：`final_answer_parsable=False` 的调用与空文本/截断高度重合。

## 5. 意外捕获（AAR 4.5）

- 意外 1：HTTP 200 / `finish_reason=stop` 但可见文本为空——状态码视角完全正常；
- 意外 2：早期报告中的计数错误 → 在 2026-11-20 material follow-up 中自我更正并保留记录（对应 #1781 时间线）；
- 意外 3：Responses 协议的 usage 全零，导致“按 token 计费/统计”类检查失效；
- 处理：以上均先记录为 surprise，再进入失败类命名，不回写为“已知结论”。

## 6. 跨版本对照（AAR 4.6）

- 同 40 题 × 三协议（chat / responses / anthropic）对照；
- chat 协议：40/40 成功、终止符率 100%；
- responses 协议：35/40 成功（5 条无 `response.completed`）；
- anthropic 协议：37/40 成功（3 条 max_tokens 空文本）；
- 对照结论：**同一题在 chat 通过、在 responses/anthropic 失败** → 判决必须协议条件化，不能跨协议共用一个 verdict。

## 7. 时间线（AAR 4.7）

| 协议 | 延迟 p50 | 延迟 p90 | 首 token p50 | 说明 |
|---|---|---|---|---|
| anthropic | 3.809 | 11.307 | 3.246 | 事件均值 889.8 |
| chat | 1.245 | 1.696 | 0.675 | 事件均值 140.9 |
| responses | 3.979 | 10.8 | 3.192 | 事件均值 842.5 |

形状观察：失败调用并非集中在“慢调用”；EMPTY_TEXT 的延迟与成功样本同量级（约 10–12s），
说明失败不是超时导致，而是**终止语义/输出通道**问题。

## 8. 确定性重放（AAR 4.8）

- 重放键：`protocol + requested_model + dataset + problem_id + prompt_sha256 + 采样参数`；
- 输出校验：`final_answer_sha256` 与 `reference_answer_sha256` 对比、`answer_status` 判定；
- 公开记录不含 prompt 原文/模型输出，重放需在本地按原始数据集行号重建输入（`problem_id` 即行标识）；
- 该设计使“失败可复核、修复可 A/B”成立（对应 #861 的 deterministic replay 原语）。

## 9. Known-bad 回归集（对应 XuanJi-ISA #973）

8 条失败调用可作为终止语义检测器的公开 known-bad 集合：

| 协议 | 失败类 | 条数 | 为什么“显然坏” |
|---|---|---|---|
| responses | EMPTY_TEXT | 4 | 无可见文本且无 `response.completed` |
| responses | STREAM_INCOMPLETE | 1 | 有文本但答案不可解析、无终止符 |
| anthropic | max_tokens 截断空文本 | 3 | 有截断信号但可见输出为空 |

任何检测器应先在以上 8 条全部检出，再进入正常样本评估（对应 #973“先问检测器能不能检测已知坏样本”）。

## 10. 边界

- 小样本：N=40 题 × 3 协议，单次运行；不做统计显著性声明；
- 非官方结论：仅工程观察，不推断官方动机；
- 数据脱敏：不含 prompt/输出原文、密钥、内部路径；
- 本报告是 #861 AAR 格式的**实例附件**，不评价论文质量。

生成时间：2026-12-02｜数据版本：2026-11-16T02:45:03Z｜生成者：@yin-kang83


## 11. 720 次扩展样本：协议 × 数据 × 失败类分档统计

> 来源：`llm-api-contract` 公开报告 `reports/2026-11-21-extended-720.md` 与 `reports/2026-11-21-budget-ladder.md`。
> 样本：120 道新题（GSM8K 60 + MATH 60，与 120 条核心记录不重叠）× 3 协议 × 2 次重复 = **720 次**；temperature=0，max_tokens=2000，stream=true，单次无重试；总耗时 2,892.7 秒。

### 11.1 总表

| 协议 | 调用 | 成功 | 成功率 | 终止事件率 | 失败类型 |
|---|---:|---:|---:|---:|---|
| chat | 240 | 240 | 100% | 100% | 0 |
| responses | 240 | 196 | 81.7% | 81.7% | 37 EMPTY_TEXT + 7 STREAM_INCOMPLETE |
| anthropic | 240 | 202 | 84.2% | 100% | 38 EMPTY_TEXT（max_tokens）|

- 合计：720 次调用，**82 条失败（11.4%）**；
- 82 条失败中 **81 条来自 MATH**（GSM8K 仅 1 条）。

### 11.2 按数据集拆分

| 协议 | GSM8K 失败/调用 | MATH 失败/调用 |
|---|---:|---:|
| responses | 1/120 | **43/120（35.8%）** |
| anthropic | 0/120 | **38/120（31.7%）** |

### 11.3 失败稳定性（分档口径之一：题号 × 重复）

- 29 个失败题号（60 道新 MATH 中 29 道至少失败一次）；
- 其中 **20 个题号同时被 Responses 与 Anthropic 命中**；
- Responses 有 18 个题号两次重复均失败；Anthropic 有 15 个题号两次重复均失败；
- 结论：失败不是随机单次，存在**稳定难例**——检测器需按题号做跨重复一致性检查。

### 11.4 预算阶梯（max_tokens 2000 → 32768）

| 预算 | 样本 | Responses 成功 | Anthropic 成功 |
|---|---:|---:|---:|
| 2000 | 10 题 × 2 协议 × 2 | 1/20 | 0/20 |
| 4000 | 同 10 题 | 4/20 | 4/20 |
| 8000 | 6 题 | 4/6 | 4/6 |
| 16000 | 8000 仍失败的 2 题 | 1/2 | 2/2 |
| 32768 | 1 道最难单题（10271 / Responses）| **1/1（成功）** | — |

关键单题（10271 / Responses）：16000 预算 → EMPTY_TEXT、output tokens 缺失、16,005 事件；**32768 → 成功，16,246 output tokens、1,419 字符、completed**。
解释修正：Responses 失败流末尾是 `response.incomplete`（有终止信号），此前"协议无终止"的表述已更正为"预算不足导致完成不了"。

### 11.5 公开工件汇总

| 工件 | 链接 |
|---|---|
| 120 条核心记录 + 8 失败 + AAR 实例报告 | https://github.com/yin-kang83/streaming-early-stop-demo/tree/main/evidence/api-compatibility |
| 720 次扩展样本报告 | https://github.com/yin-kang83/llm-api-contract/blob/main/reports/2026-11-21-extended-720.md |
| 预算阶梯报告 | https://github.com/yin-kang83/llm-api-contract/blob/main/reports/2026-11-21-budget-ladder.md |
| 契约检查器 | https://github.com/yin-kang83/llm-api-contract |
| 报告 DOI | https://doi.org/10.5281/zenodo.24269158 |

> 边界：720 次样本为单 provider、单版本、temperature=0 的一次运行；不构成模型能力排名。
