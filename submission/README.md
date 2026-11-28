# weekly-skill：文献总结与结构化笔记

把一个真实 PDF 论文变成**与原文自身章节对齐、字段齐备、每条关键结论可用"页码+原文短引"回链、并对未报告/无法判断/冲突如实标注**的结构化笔记。产出的 `result.json` 可直接被下一次阅读、写作或检索复用。

## 1. 适用与不适用

**适用**：任务要求对提供的科研论文做总结、解析、翻译、问答、提取、核验或知识结构化，且给定了材料文件与任务说明（平台固定案例即此类输入）。

**不适用**（邻近非触发）：没有材料文件、只能凭记忆回答；创意写作或虚构内容；非科研文档；问题可脱离原文证据（此时不应伪造页码与引文）。

## 2. 输入

| 输入 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、任务摘要、材料路径、`output_contract` 字段定义、证据范围 |
| `task.md` | 任务动作（总结/翻译/问答/提取/核验）、目标语言、粒度要求 |
| 材料 PDF | 真实论文；平台不提供预抽取答案层，必须实际解析 |

`output_contract` 的字段名是硬约束：**原样保留，不重命名、不合并、不省略**。

## 3. 输出

| 输出 | 说明 |
|---|---|
| `/app/output/result.json` | 含 `case_id`、全部 `output_contract` 字段、`note`、`sources`、`uncertainty`、`status`、`status_reason`、`change_log`、`semantic_validation` |
| 笔记 Markdown | 由 `assets/note-template.md` 渲染，供人工复核 |
| `/app/work/*` | `structure.json`、`pages.jsonl` 等中间证据，便于审计 |

`note` 的结构（论文卡片、章节笔记、知识点）与锚点格式见 `references/note-schema.md`。

## 4. 快速开始

```bash
# 1) 解析材料：得到章节骨架与逐页文本
python scripts/extract_structure.py --pdf /input/paper.pdf --out /app/work/paper

# 2) 按 note-schema 撰写 /app/output/result.json（先写 early partial，再改进）

# 3) 结构自检（契约字段、状态、章节顺序、页码+引文锚点）
python scripts/validate_result.py \
  --result /app/output/result.json \
  --case /input/case.json \
  --pages /app/work/paper.pages.jsonl \
  --structure /app/work/paper.structure.json
```

`extract_structure.py` 退出码：`0` 成功、`2` 参数错误、`3` 无可用解析器、`4` 解析失败。
`validate_result.py` 退出码：`0` 无结构错误（警告可有）、`1` 存在结构错误、`2` 输入不可读。

## 5. 关键方法

1. **字号优先的章节识别**：用 `pdftohtml -xml` 的字号与坐标，以逐页正文基准（按字符数加权中位数）比较；确认信号包括尾点编号、无尾点层级编号（`3.1`）、裸编号行与标题行合并、canonical 标题与标题词表（含中文）。排除信号包括目录点线、图注、表格行、编号前导零、标题首字母小写、偏离正文左边距的行；small-caps 造成的 `I NTRODUCTION` 会被还原。无 `pdftohtml` 时降级为 `pdftotext -layout`，并在 `mode` 与 `warnings` 中如实记录。
2. **文档级字体表**：`pdf2xml` 的 `fontspec` 按页增量声明、字体 id 全局共享；脚本按文档累积字体表，避免后续页字号丢失（这是常见实现错误）。
3. **行重建与双栏阅读顺序**：同一 `top` 带内按 `left` 排序，遇到大水平间隙或"左半页→右半页"跳变即拆行；再用正文行左边距的聚类（约 3% 页宽容差）判定真双栏，取"左密簇 + 中部密簇"作右栏边界，双栏页按列优先排序。图表页的零散标签不形成中部密簇；个别图表密集页仍可能被判为多栏，但实测引文锚点不受影响（见 §9 自查）。
4. **引文可机检锚点**：每个关键论断给 `{page, section, quote}`，`quote` 为该页逐字片段；校验器做"去连字符换行 + 去空白 + 小写"归一化后按页子串匹配，未命中记为警告并计数。这样"找得回"不是自述，而是可重复核对的检查。
5. **三分类不确定性**：`not_reported`（确实没写，附已检索位置）、`cannot_determine`（有材料但读不准）、`conflicts`（内部或与任务冲突，附双方锚点），三者在 `uncertainty` 中并列，另有 `out_of_scope` 记录按任务范围主动跳过的部分。

## 6. 状态语义

`success` / `partial` / `failed` / `blocked` / `material_missing` / `cannot_determine` / `refused` / `not_run`。
`partial` 必须给出 `status_reason` 与续接点；`material_missing` 与 `cannot_determine` 分开（前者没有材料，后者有材料但证据不足）。

## 7. 依赖与环境

| 依赖 | 用途 | 缺失时 |
|---|---|---|
| Python 3.8+（仅标准库） | 运行两个脚本 | 用宿主 Agent 能力手工完成，锚点降级 |
| `pdftohtml`（poppler） | 字号/坐标解析（首选） | 自动降级到 `pdftotext` |
| `pdftotext`（poppler） | 逐页文本与引文核对 | 用宿主 PDF 能力，`mode=agent` |

脚本不安装依赖、不联网、不修改环境；路径以 `--pdf/--out` 显式传入，退出码非零表示失败。

## 8. 限制与失败处理

- **扫描件/无文本层**：脚本以"单页字符数 < 50"告警；此时应渲染页图交宿主视觉能力阅读，锚点降为"页 + 图区描述"，数值类信息标 `cannot_determine`；无 OCR 且无视觉时标 `blocked`，不编造正文。
- **加密/权限受限**：`status=failed`，记录文件与错误类型，不尝试绕过权限。
- **双栏错序**：见 §5 第 5 条；仍异常时在 `change_log` 记录策略并抽样人工核对。
- **图表/公式**：以 caption/编号锚定，不逐格转录表格数值；缺失时标 `cannot_determine`。
- **超长文档**：分段处理并保留游标，预算耗尽时写 `partial` + 已处理页范围。
- **非中文论文**：按 `task.md` 指定语言输出；原文引文保持原文，不强行翻译后再引用。

## 9. 自查清单

1. `case_id` 与 `case.json` 一致；`output_contract` 字段一个不少。
2. `note.sections` 的顺序与层级与原文一致，未套用通用模板。
3. 每条关键结论都有 `{page, quote}`，且 `validate_result.py` 报告 `anchors_unverified=0`。
4. 三个量化指标达标：分节锚点覆盖率 ≥60%、数值论断锚点率 ≥80%、知识点重复数为 0。
5. `anchors_verified_loose` 若大于 0，说明有引文落在公式区间（字形被替换），改引周围散文。
6. `paper_card` 六要素齐全；缺失项写 `not_reported`/`cannot_determine` 而不是留空或编造。
7. `status=partial` 时已写 `status_reason` 与续接点。
8. `semantic_validation` 如实填写；结构校验通过不等于语义正确。

## 9.1 语义纪律（源自独立复核发现的错误）

对一篇 6 页论文笔记的独立核对（50 条断言）未发现编造，但 9 条存在轻微偏差，集中在"在证据边缘补写"。写作时按 `SKILL.md` §1.5 的六条自查：限定语不可截断、不添加原文未明示的关系、数值只在证据范围内给、区分本文实测与作者外推、章节与图表按印刷位置归属、机制描述保留因果两端。

## 10. 最小调用示例

见 `examples/`：`case.example.json`（输入）、`result.example.json`（示意输出）、`note.example.md`（渲染笔记）。
示例基于 `tests/make_synthetic_pdf.py` 生成的三页合成 PDF，**明确不是真实论文结论，也不是平台正式案例结果**。

## 11. 版本与维护

- 运行时文件：`SKILL.md`、`references/`、`scripts/`、`assets/`。
- 字段字典与锚点格式：`references/note-schema.md`；解析与降级：`references/pdf-parsing.md`；不确定性措辞：`references/uncertainty.md`。
- 修改脚本后应重跑 `tests/run_tests.py`（合成真值、双栏、无文本层、校验器正负例、真实论文与 5 篇多论文语料的一致性断言、包约束）。
