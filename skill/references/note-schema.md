# 笔记 Schema 与锚点格式

本文件定义 `result.json` 中 `note` 的结构、字段语义与锚点格式。字段名固定；`output_contract` 的字段由 `case.json` 决定，二者不冲突时并列保留。

## 1. 顶层形状

```json
{
  "case_id": "<来自 case.json>",
  "<output_contract 字段 1>": "...",
  "<output_contract 字段 2>": "...",
  "note": { "paper": {}, "paper_card": {}, "sections": [], "knowledge_points": [] },
  "sources": [ { "file": "...", "pages": 36, "mode": "font|text|hybrid|agent", "sha256": "..." } ],
  "uncertainty": { "not_reported": [], "cannot_determine": [], "conflicts": [], "out_of_scope": [] },
  "status": "success|partial|failed|blocked|material_missing|cannot_determine|refused|not_run",
  "status_reason": "...",
  "change_log": [ { "step": "...", "action": "..." } ],
  "semantic_validation": "not_performed|performed"
}
```

**契约字段映射**：`output_contract` 的字段必须逐个出现。若契约要求 `string` 而本 schema 用富对象，契约字段填纯文本 `value`，富对象留在 `note`；两者不得矛盾。契约字段为空会被校验器记为 warning。

**mode 取值**：`hybrid` 表示章节结构来自 pdftohtml 字号、页文本来自 pdftotext（推荐默认）；`structure_mode`/`text_mode` 分别记录两层来源。`font`/`text` 表示两层同源；`agent` 表示由宿主 PDF 能力完成。

## 2. 锚点（Anchor）

所有关键论断使用同一锚点对象：

```json
{ "page": 12, "section": "4.2. Results", "quote": "exactly as printed on that page" }
```

| 字段 | 规则 |
|---|---|
| page | PDF 物理页码（从 1 起），必须与 `pages.jsonl` 的 `page` 一致 |
| section | 该页所属章节标题（与 `sections[].title` 一致） |
| quote | 该页逐字出现的连续片段，≤15 词；允许空白归一化后匹配 |
| figure/table | 图表锚点加 `"figure": "Table 3"`，`quote` 取 caption 片段 |
| equation | 公式锚点加 `"equation": "Eq. 2"`，`quote` 取公式附近文字 |

**引文宁可短而真，不可长而编。** 校验器按页做空白归一化子串匹配；匹配失败会在 `warnings` 中报告。

**两种匹配结果分开计数**：`anchors_verified` 为精确命中；`anchors_verified_loose` 为"剥离数学/符号字形后才命中"。后者说明引文落在公式区间——公式里的 `0.50` 在文本层可能被渲染成 `0𝑌50`，此时应改引公式周围的散文，而不是公式本身。

**校验器同时给出三个可量化指标**（`--json` 的 `metrics`）：

| 指标 | 含义 | 建议阈值 |
|---|---|---|
| `section_anchor_coverage` | 有锚点的章节 / 有内容的章节 | ≥0.6，理想 1.0 |
| `numeric_anchor_rate` | 带锚点的数值论断 / 全部数值论断 | ≥0.8，理想 1.0 |
| `duplicate_knowledge_points` | 术语归一后重复的知识点条数 | 0 |

覆盖率或数值锚点率低于阈值会记 warning；`duplicate_knowledge_points` 同时检查别名与术语的撞车。

## 3. paper

```json
{
  "title": { "value": "...", "anchor": {} },
  "authors": [ "..." ],
  "venue_year": "...",
  "identifier": { "type": "doi|arxiv|pmid|none", "value": "..." }
}
```

## 4. paper_card（六要素，缺一不可）

| 字段 | 语义 | 缺失时 |
|---|---|---|
| research_question | 论文要回答的问题（原文表述优先） | `not_reported` + 已检索位置 |
| data | 数据集/样本/来源/规模/划分 | 同上 |
| method | 方法、模型、实验设置 | 同上 |
| conditions | 让结论成立的前提（数据规模、硬件、假设、适用范围） | 同上 |
| key_findings | 主要发现：**≥3 条**，且含论文报告的关键数值与单位/口径（如 `a=0.50`、`67.5%`、`n=169`） | 同上 |
| limitations | 作者承认的局限 + 你识别但未声明的边界（分开标注） | 同上 |

每项均为 `{ "value": ..., "anchor": {...}, "status": "reported|not_reported|cannot_determine" }`。

## 5. sections（与原文章节一一对应）

```json
{
  "order": 1,
  "level": 1,
  "title": "1. Introduction",
  "page_start": 1,
  "page_end": 3,
  "purpose": { "value": "...", "anchor": {} },
  "method": { "value": "...", "anchor": {} },
  "results": { "value": "...", "anchor": {} },
  "conclusion": { "value": "...", "anchor": {} },
  "links_to_prev": "本节承接/回应哪一节，依据是什么",
  "notes": "可选"
}
```

- `order` 严格按原文顺序；`level` 取编号层级。
- 某节没有"方法"或"结果"时写 `not_reported`，不要用相邻节内容填充。
- 不合并节、不新增原文章节、不按模板重排。

## 6. knowledge_points（可检索条目）

```json
{
  "id": "KP-001",
  "type": "concept|variable|method|finding|dataset|metric",
  "term": "规范化术语",
  "aliases": ["同义表述", "缩写"],
  "definition": "一句话定义（基于原文）",
  "anchor": {},
  "related": ["KP-002"]
}
```

- `id` 唯一、稳定；同一术语只保留一条，同义并入 `aliases`。
- 缩写首次出现处作为锚点优先。

## 7. 状态与自检字段

- `status` 取 §1 枚举；`partial` 必须给 `status_reason` 与续接点。
- `semantic_validation`：未做人工/模型语义复核时写 `not_performed`，不得写 `performed`。
- `change_log` 至少记录：解析方式、章节校正、锚点核对、校验器结果。
