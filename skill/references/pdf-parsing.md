# PDF 解析、章节识别与降级

## 1. 工具优先级

| 优先级 | 工具 | 得到什么 | 用途 |
|---|---|---|---|
| 1 | `pdftohtml -xml` | 每段文本的字号、字体、top/left 坐标、页码 | 字号驱动的标题识别（最可靠） |
| 2 | `pdftotext -layout` | 保留版式的逐页文本，页间以 `\f` 分隔 | 正文阅读、引文核对 |
| 3 | 宿主 Agent 自带 PDF 能力 | 视宿主而定 | 前两者都不可用时兜底 |

`scripts/extract_structure.py` 自动按 1→2 降级，并输出 `mode` / `structure_mode` / `text_mode` 说明实际用的哪一层。默认 `mode=hybrid`：章节结构用 1（字号），页文本用 2（阅读顺序更稳）；**双栏页逐页改用字体模式的按栏顺序文本**，单栏页保留 pdftotext 文本。

## 2. 逐页文本与页码

```bash
pdftotext -layout -enc UTF-8 paper.pdf paper.txt
```

- 页分隔符是换页符 `\f`（U+000C）。按 `\f` 切分后第 i 段即第 i 页（1 起）。
- 校验：`formfeed 数 == 页数 - 1`（最后一页后无分隔符）或 `== 页数`，以 `pdfinfo` 的 `Pages` 为准。
- 输出 `pages.jsonl` 每行 `{"page": 1, "text": "..."}`，供锚点核对。

## 3. 章节识别（字号优先）

正文与标题的字号通常不同（例：正文 9–13pt，一级标题 15–19pt）。算法：

1. **文档级正文基准**：对所有文本元素按字符数加权取中位数，避免被图表页带偏（图表页字号普遍偏大）。
2. **候选行**：同一页内按 `top` 聚类成行；行长 ≤120 字符；最大字号 ≥ 正文基准 + 1.5。
3. **确认信号**（满足其一，且排除图表内标签）：
   - 编号模式 `^\d+(\.\d+)*\.?\s+\S` 且后接非纯数字；
   - 标题词表命中（Introduction / Related Work / Background / Methods / Materials / Results / Discussion / Conclusion / Limitations / References / Appendix / Acknowledgments / Experiments / Evaluation / Analysis / Approach）；
   - 加粗（XML 中 `<b>`）且字号 ≥ 基准 + 2。
4. **排除信号**：表格行（同行含 ≥3 个数字列）、脚注（页底、以数字开头、字号等于正文）、图内标签（位于图区且极短）、行尾为句号的长句。
5. **多行标题合并**：连续候选行、同字号、上一行不以句号结尾 → 合并为一个标题。
6. **层级**：按编号点数推断 level；无编号但字号最大者视为 level 1。

## 4. 双栏与错序

- `-layout` 在双栏 PDF 上可能把左右栏交错。处置：
  1. 用 `pdftohtml -xml` 的 `left` 坐标把文本分到左/右栏（以页宽中点分界），先左栏后右栏重排；
  2. 重排后校验标题顺序是否为 1→2→3…；不单调则回退到逐栏独立读取；
  3. 在 `change_log` 记录所用策略。
- 三栏及以上：按 `left` 聚类峰数判断栏数，同样先列后行重排。

## 5. 扫描件与无文本层

判定：`pdftotext` 输出字符数 / 页数 < 50，或单页几乎全空白。

处置顺序：
1. `pdftoppm -r 150 -png` 渲染页图，用宿主视觉能力阅读；锚点降为"页 + 图区描述"，并标 `cannot_determine` 具体数值。
2. 若宿主有 OCR 且任务要求精确引文：OCR 后仍需人工/视觉抽查，`mode=ocr`。
3. 都没有：`status=blocked`，说明缺哪一层证据，不得编造正文。

## 6. 加密与权限

`pdfinfo` 显示 `Encrypted: yes` 且无法解密 → `status=failed`，记录文件路径与错误类型；不要尝试绕过权限。

## 7. 超长文档与预算

- 先处理正文（含结论），附录按需。
- 每完成一部分即写 early `result.json`（`status=partial`），记录已处理页范围与续接游标。
- 预算将尽时停止扩张，保住已有结果与锚点。

## 8. 图表与公式

- 图表以 caption 定位：`"figure": "Table 3"`，`quote` 取 caption 前若干词。
- 表格数值不逐格转录（版式易错）；只记录关键数值并给 caption 锚点，必要时注明"表格数值以原文为准"。
- 公式以编号定位（`Eq. 2`），不得重排公式字符。
- **上下标会被压平**：pdftotext 常把 `6 × 10^18` 输出成 `6 × 1018`、`10^-3` 输出成 `10−3`。遇到指数/单位/公式数值时，优先与图表 caption 交叉核对；无法确认则标 `cannot_determine`，不得按上下文猜指数。
