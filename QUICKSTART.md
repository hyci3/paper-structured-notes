# 快速上手（5 分钟）

把一篇论文 PDF 变成章节对齐、可回链、带不确定性标注的结构化笔记。

## 1. 依赖

| 依赖 | 版本 | 用途 |
|---|---|---|
| Python | ≥3.9（仅标准库） | 运行三个脚本 |
| poppler `pdftohtml` / `pdftotext` / `pdftoppm` | ≥22 | 解析 PDF、渲染页面 |
| 无 poppler 时 | — | 脚本降级为纯文本模式，或由宿主 PDF 能力接管 |

## 2. 四步命令链

```bash
# ① 解析：得到章节骨架与逐页文本
python scripts/extract_structure.py --pdf paper.pdf --out work/paper
#   → work/paper.structure.json（章节、页码、告警）
#   → work/paper.pages.jsonl（逐页文本，锚点核对的依据）

# ② 写笔记：按 case.json 的 output_contract 逐字段填写
#   字段定义见 references/note-schema.md；每条关键结论带 {page, quote}

# ③ 自检：契约、状态、章节顺序、页码与引文锚点、覆盖指标
python scripts/validate_result.py \
  --result output/result.json --case input/case.json \
  --pages work/paper.pages.jsonl --structure work/paper.structure.json
#   输出示例：
#   valid=True  contract_fields=6  anchors=111 (verified=102, loose=9, unverified=0)
#   coverage: 7/7 sections anchored (100%); numeric claims anchored 18/18 (100%); knowledge_points 10

# ④ 渲染人类可读笔记
python scripts/render_note.py --result output/result.json --out output/note.md
```

## 3. 字段总表（详细定义见 `references/note-schema.md`）

| 位置 | 字段 | 说明 |
|---|---|---|
| 顶层 | `case_id` | 与 case.json 一致，缺失即报错 |
| 顶层 | `output_contract` 各字段 | 名称原样保留；声明为 string 时填纯文本 |
| 顶层 | `status` | `success` / `partial` / `blocked` / `cannot_determine` / `failed` 等枚举 |
| 顶层 | `uncertainty` | `not_reported` / `cannot_determine` / `conflicts` / `out_of_scope` |
| `note.paper_card` | 六要素 | research_question / data / method / conditions / key_findings / limitations |
| `note.sections[]` | 章节笔记 | purpose / method / results / conclusion / links_to_prev |
| `note.knowledge_points[]` | 知识点 | id / type / term / aliases / definition / anchor |
| 任意 | `anchor` | `{page, section, quote}`，quote ≤15 词且逐字出现 |

## 4. 三个指标怎么读

| 指标 | 含义 | 处理 |
|---|---|---|
| `section_anchor_coverage` | 有锚点的章节占比 | 低于 60% 说明有章节没证据，回去补 |
| `numeric_anchor_rate` | 数值论断带锚点比例 | 低于 80% 说明有数字没出处 |
| `anchors_verified_loose` | 剥离数学字形后才命中 | 公式区间引文，改引周围散文 |

## 5. 常见坑

| 现象 | 原因 | 处置 |
|---|---|---|
| `invalid status: 'complete'` | 自造状态值 | 只能使用枚举内取值 |
| 引文校验失败 | 跨行连字符、公式字形、页码错 | 换短句；公式改引散文；核对页码 |
| 章节比预期少 | 标题无编号且字号不突出 | 人工补检；脚本给的是候选不是真值 |
| `Abstract` 不在结构里 | 该标签未被写入文本层 | 正常现象，按 canonical 名称处理 |
| 扫描件 0 章节 | 无文本层 | 视觉/OCR；文本依赖项标 `cannot_determine` |
| 退出码 5 | PDF 加密 | 解密后重试，或视觉读取并标 `blocked` |
