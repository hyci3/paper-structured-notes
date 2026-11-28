---
name: weekly-skill
description: Turn a real research paper (PDF) into a chapter-aligned, field-complete, anchor-verifiable structured note. Use when a task asks to summarize, parse, translate, extract, verify, or structure a scientific paper and supplies a paper file plus task description (for example /input/case.json and task.md). Produces result.json carrying case_id, every original output_contract field, per-claim page+quote anchors, and explicit not-reported / cannot-determine / conflict markers. Do not use when no paper file is supplied, for creative writing, or for questions that can be answered without the source.
---

# 文献总结与结构化笔记（weekly-skill）

把一篇真实论文变成"对得上、留得住、找得回、用得上"的结构化笔记。核心不是写一段通顺摘要，而是：**结构取自论文自身章节，字段覆盖研究要素，每条关键结论可用页码+原文短引回链，未报告与无法判断如实分开**。

## 0. 运行契约（先读，违反即失败）

1. 先读 `/input/case.json` 与 `task.md`；`case.json` 决定 `case_id`、材料路径、`output_contract` 字段与证据范围。**字段名必须原样保留，不得重命名、合并或省略。**
2. 结果写 `/app/output/result.json`，必须含 `case_id` 与 `output_contract` 的每个字段。工作文件放 `/app/work`。若这些绝对路径不存在（本地试用），以 case/task 给出的路径或当前工作目录为准，并在 `sources`/`change_log` 记录实际路径。
3. 预算：64 次模型请求、900 秒、单响应 16384 token。**先落一版可用结果再改进**，不要攒到最后。
4. 禁止：编造数值/页码/引文；把未报告写成已报告；把推测写成结论；套用与论文无关的通用摘要模板。

## 1. 主流程

### 步骤 1：读输入，锁定契约
- 读 `case.json`：取 `case_id`、材料路径、`output_contract`（字段名与类型）、输入约束、评分证据范围。
- 读 `task.md`：取任务动作（总结/解析/翻译/问答/提取/核验/结构化）、目标语言、粒度要求。
- 为 `output_contract` 的**每个字段**记下它要求的内容；最终 `result.json` 中每个字段都必须用 `note` 对应内容或任务语义**显式填充**，不得只把内容放进 `note` 而让契约字段为空。
- 若契约字段声明为 `string` 而 `note` 用富对象（`{value, anchor}`），契约字段填纯文本 `value`，完整对象留在 `note`；两者语义必须一致。
- 若 `task.md` 与 `case.json` 冲突：以 `task.md` 的**任务动作**与 `case.json` 的**输出字段**为准，并在 `uncertainty.conflicts` 记录冲突。

### 步骤 2：解析材料（真实文件，不靠标签猜测）
- 首选 `scripts/extract_structure.py`：调用 pdftohtml 取字号/位置，或 pdftotext 取带页码文本，输出 `structure.json` 与 `pages.jsonl`（逐页文本）。
- 命令：`python scripts/extract_structure.py --pdf <PDF> --out <OUT_PREFIX>`
- 产物固定为 `<OUT_PREFIX>.structure.json` 与 `<OUT_PREFIX>.pages.jsonl`（例：`--out /app/work/paper` → `paper.structure.json`、`paper.pages.jsonl`）；校验时把这两个路径分别传给 `--structure` 与 `--pages`，不要改名。
- 默认 `mode=hybrid`：**章节结构来自 pdftohtml 字号，页文本来自 pdftotext**（pdftotext 的阅读顺序更稳，避免标题页/作者块被误判为双栏）。`structure_mode` 与 `text_mode` 会分别记录；仅当 pdftotext 不可用时退回字体模式的页文本。
- 无 pdftohtml 时脚本自动降级为 pdftotext 纯文本；两者都不可用时，用宿主 Agent 自带的 PDF 读取能力，并**降低锚点粒度声明**（如只给章节级）。
- 扫描件无文本层：先判断（文本层字符数极少/大量空白），按 `references/pdf-parsing.md` 的降级表处理，不得臆造内容。

### 步骤 3：对齐章节结构（对得上）
- 以脚本输出的 `sections` 为骨架，**逐条核对是否与论文真实标题一致**；脚本给出的是候选，不是真相。
- 剔除误报（脚注、表格行、图内标签），补漏（多行标题、无编号但字号突出的节）。
- 章节顺序、层级（1 / 1.1 / 1.1.1）必须与原文一致；不得按 IMRaD 模板重排。
- 保留章节之间的承接关系（本节依赖/回应哪一节）。

### 步骤 4：抽取内容（留得住）
按 `references/note-schema.md` 填三类内容：
- **论文卡片**：研究问题、数据、方法与条件、主要发现、局限与前提条件。
- **章节摘要**：每节的目的、方法、结果、结论；无对应内容时写 `not_reported`，不要编。
- **知识点**：概念/变量/方法/结论的可检索条目，术语归一、同义合并、去重。

**内容下限（不满足就等于没完成任务）**：

1. `key_findings` 至少 3 条独立发现，逐条可核；只写一句概括视为未完成。
2. 论文报告了定量结果时，`key_findings` **必须包含其中至少一个具体数值及其单位或口径**（如缩放指数 `a=0.50`、准确率 `67.5%`、样本量、效应量）。删掉核心数字只留下"显著提升""等比例扩展"这类定性话，是常见且严重的失败模式。
3. `summary_zh` 要能让没读过原文的人知道**结论是什么、依据是什么**，至少包含一条量化结果。
4. 材料只覆盖文档一部分时（页数少于全文、或任务限定范围），必须在 `limitations` 或 `uncertainty.out_of_scope` 写明这条边界。

### 步骤 5：回链锚点（找得回）
- 每条关键结论附锚点：`{"page": N, "section": "…", "quote": "原文短引（≤15 词，逐字）"}`。
- `quote` 必须是该页真实出现的连续片段；脚本/校验器会按页核对。宁可锚点粗一点，也不要给假页码。
- 图表用 `{"figure": "Table 3", "page": N, "quote": "caption 片段"}`。
- 公式用 `{"equation": "Eq. 2", "page": N, "quote": "…"}`。

### 步骤 6：标注不确定性（诚实边界）
按 `references/uncertainty.md` 分开记录：
- `not_reported`：论文确实没写（如有，给出"已检索位置"）。
- `cannot_determine`：有材料但证据不足以下结论。
- `conflicts`：材料内部或材料与任务要求冲突。

### 步骤 7：落盘与自检
- 先写 early `result.json`（可 `status=partial`），再改进后覆盖。
- `status` 判定：若 `task.md` 明确限定处理范围且该范围已全部完成，写 `success`，其余部分放进 `uncertainty.out_of_scope`；只有**限定范围内仍有缺口**时才写 `partial`。
- 先按 `output_contract` 逐字段写出主结果（字段名原样），再把完整结构放进 `note`；两者内容必须一致，不得互相矛盾。
- 原子写：先写临时文件再重命名，避免半截 JSON。
- 运行 `python scripts/validate_result.py --result /app/output/result.json --case /input/case.json --pages <pages.jsonl> --structure <structure.json>`。
- 读它的三个量化指标：分节锚点覆盖率、数值论断锚点率、知识点重复数。覆盖率低于 60% 或数值锚点率低于 80% 时，补齐锚点再提交。
- 校验收到的 `loose` 计数表示"引文只有剥离数学/符号字形后才能匹配"（公式中的 `0.50` 可能被渲染成 `0𝑌50`）。这类锚点应改为引用公式**周围的散文**，而不是公式本身。
- 校验器还会报两类**内容变薄**告警：`key_findings` 通篇没有数字（而材料本身数字密集）、或长度明显偏短。出现这类告警说明核心结果被省略了，应补回而不是忽略。
- 修复校验器报告的结构问题；语义正确性仍需人工/模型复核，不得因 `valid=true` 宣称内容正确。
- 同时产出人类可读笔记：`python scripts/render_note.py --result /app/output/result.json --out /app/output/note.md`（模板约定见 `assets/note-template.md`）。

## 1.5 语义纪律（独立复核发现的错误类型，逐条对应）

对一个真实笔记做的独立语义核对（50 条断言）没有发现编造，但 9 条存在轻微偏差，全部属于"在证据边缘补写"。写作时按下列六条自查：

1. **限定语不可截断**。原文写 "for fine-tuning and inference"、"approximately match" 时，引文与结论都要带上限定语。截断后若语义反转（如把"微调推理更省算力"读成"训练更省算力"），属于事实错误。
2. **不添加原文未明示的关系**。"three different approaches" 不等于"三种独立方法"；若方法之间存在依赖（后一方法使用前一方法的输出），必须写明依赖。
3. **数值该给的必须给，不该给的坚决不给**。两件事都要做到：
   (a) 论文正面报告的关键数值（缩放指数、样本量、准确率、效应量、参数规模）必须写进 `key_findings`，并带锚点——不要因为"保守"把它们删掉，那会让笔记失去价值；
   (b) 只有确实未出现在材料里的量才写 `not_reported`，且该量不得在其他字段给值。
   判定按**具体量**进行，不按类别：方法三的指数未报告，不等于方法一、二的指数也不能写。
4. **区分"本文训练/实测"与"作者外推/引用他人"**。把作者实际训练的模型说成"外推"、把他人结果说成本文结果，都属于归属错误。
5. **章节与图表按印刷位置归属**。表注、图注不算正文章节；某表由 §1 引用、印刷在 §2 标题之前时，归属按引用位置并注明。
6. **机制描述保留因果两端**。"高估中间损失 → 低估少数据训练的收益 → 结论偏向增大模型" 不能压缩成"低估了多训练数据的收益"。

## 2. 绝对禁令
- 不重命名 / 不省略 `output_contract` 字段。
- 不编造页码、引文、数值、作者、DOI。
- 不把 `not_reported` 写成具体结论；不把 `cannot_determine` 写成事实。
- 不在无文本层时假装读到了正文。
- 不提交预制答案；每个案例必须真实读取其材料。

## 3. 降级与异常
| 情形 | 处置 |
|---|---|
| 无 pdftohtml | pdftotext 文本启发式；`mode=text` |
| 无 pdftotext 且无 PDF 工具 | 用宿主能力；`mode=agent`，锚点降为章节级 |
| 扫描件/无文本层 | 脚本退出码 0 但告警 `little or no text layer`；尝试视觉或 OCR，文本依赖项标 `cannot_determine`；不可用时 `blocked`，说明缺哪层证据 |
| 加密/权限受限 | 脚本退出码 5 并报 `password-protected`；解密或用视觉读取，仍不可读则 `blocked` + 原因，不得臆造正文 |
| 双栏错序 | `pdftotext -layout` 或 `pdftohtml` 位置聚类重排；校验标题顺序 |
| 超长文 | 分段处理，保留游标；预算耗尽写 `partial` + 续接点 |
| 非目标语言论文 | 按 `task.md` 指定语言输出；原文引文保持原文 |

## 4. 参考文件路由
- 字段字典、锚点格式、结果 JSON 形状：`references/note-schema.md`
- PDF 解析、章节识别、双栏与降级：`references/pdf-parsing.md`
- 未报告/无法判断/冲突的判定与措辞：`references/uncertainty.md`
- 人类可读笔记模板：`assets/note-template.md`
