# 最小调用示例（合成夹具）

本目录演示一次完整调用：输入 → 解析 → 结构化笔记 → 结构自检。

> **重要**：示例输入是三页合成 PDF，由 `make_example_pdf.py` 生成；示例输出仅为**格式示意**，不是真实论文结论，也不是平台正式案例结果。

## 文件

| 文件 | 说明 |
|---|---|
| `case.example.json` | 示例输入契约（`case_id`、`output_contract`、证据范围） |
| `result.example.json` | 示意输出（含 `note`、`sources`、`uncertainty`、`status`） |
| `note.example.md` | 由 `assets/note-template.md` 渲染的人类可读笔记 |
| `make_example_pdf.py` | 生成示例 PDF（三页、五个植入标题） |

## 复现

```bash
python examples/make_example_pdf.py /tmp/example.pdf basic
python scripts/extract_structure.py --pdf /tmp/example.pdf --out /tmp/example
python scripts/validate_result.py \
  --result examples/result.example.json \
  --case examples/case.example.json \
  --pages /tmp/example.pages.jsonl \
  --structure /tmp/example.structure.json
```

预期：`valid=True`，`anchors_verified=20`，`anchors_unverified=0`。
