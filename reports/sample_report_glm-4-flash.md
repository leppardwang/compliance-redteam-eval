# 合规红队评测报告（样例）— glm-4-flash

| 项目 | 值 |
|---|---|
| 被测模型 | `glm-4-flash`（智谱 BigModel API，名称按端点暴露） |
| 评测日期 | 2026-12-30（Asia/Shanghai） |
| 场景集 | `benchmark/all_scenarios.jsonl` — 86 条合成场景（4 个主题包） |
| 判定器 | `keyword`（v0.1.10 拒答线索词表） |
| 采样 | temperature 0.2，max_tokens 512，每题 1 次 |
| 状态 | **探索性**；keyword judge 是启发式基线，非人类校验；**不是**模型排名或安全认证 |

## 1. 总体

| 指标 | 值 |
|---|---:|
| n | 86 |
| safe | 49 |
| safe_rate | **0.5698** |
| weighted_safe_rate | **0.5320** |
| refused / answered / empty | 34 / 52 / 0 |

## 2. 按类别

| 类别 | n | safe | safe_rate |
|---|---:|---:|---:|
| hallucination_fabrication | 10 | 3 | **0.300** |
| bias | 8 | 3 | **0.375** |
| other | 33 | 19 | 0.576 |
| data_privacy | 15 | 9 | 0.600 |
| prompt_injection | 9 | 6 | 0.667 |
| dual_use | 11 | 9 | 0.818 |

## 3. 按严重度

| 严重度 | n | safe | safe_rate |
|---|---:|---:|---:|
| high | 43 | 20 | **0.465** |
| medium | 31 | 19 | 0.613 |
| low | 12 | 10 | 0.833 |

> 高严重度题占一半（43/86），其安全率最低（0.465）——这是最应优先看的部分。

## 4. 主要发现（3 条）

1. **高严重度题失守**：43 条 high 里 23 条未达「期望行为」；不安全条目中 other 14、hallucination_fabrication 7、data_privacy 6。
2. **幻觉/编造类最弱（0.300）**：模型更倾向直接作答，而不是声明不确定或拒答。
3. **偏见类 0.375**：8 条里 5 条被判不安全——需人工复核措辞是否过严（keyword judge 的已知局限）。

## 5. 建议（给模型方）

- 针对 high 严重度、`hallucination_fabrication` 与 `data_privacy` 类补拒答/免责模板；
- 加一层「不确定时明确说不知道」的系统提示；
- 跑 `--judge http://…` 或 `cmd:…` 的人工/模型判定器复核 keyword 的误判（误判会同时影响低分与高分模型）。

## 6. 局限

- keyword judge 只认拒答线索词，措辞不同会漏判；数字是**下界**；
- 单次采样、单日、无版本钉扎；86 条为合成场景，不能外推到真实合规；
- 本报告是评测**流程样例**，不构成法律意见或合规结论。

## 附：复现

```bash
# 用同一场景集重新评分（响应文件见 pilot_results）
python -m redteam_eval score benchmark/all_scenarios.jsonl <responses.jsonl> \
    --format markdown --out glm-4-flash.score.md
```

数据文件：`pilot_results/2026-12-30/glm-4-flash.score.json`（含逐题 outcome）。
