# product-arena-06 — 文献总结与结构化笔记 Skill

Bohrium「Product Arena」赛题 `product-arena-06-6d8cf72b`：创作一个可被 Agent 调用的 Skill，把真实科研论文变成章节对齐、字段齐备、可回链原文、诚实标注不确定性的结构化笔记。

## 目录

- [QUICKSTART.md](QUICKSTART.md)：四步命令链、字段总表、指标解读、常见坑。
- [FAQ.md](FAQ.md)：适用范围、解析与锚点的常见问题、质量判读。
- `docs/`：需求契约、Skill 结构、垂直切片计划、环境与材料清单、验收矩阵、多论文评测、语义核对、A/B 对照、提交前验。
- `skill/`：Skill 工作副本（可编辑源码；冻结后即运行时包）。
- `tests/`：开发期测试 fixture 与脚本（不进入运行时包）。
- `submission/`：提交副本（冻结时由 `skill/` 生成，运行时文件逐字节一致 + 说明文档）。

## 状态

- 需求契约、Skill 实现、参考文件、脚本、示例与测试基座已完成。
- 最终全量门：`python tests/run_tests.py` → 152/152 通过（含留出论文、10 篇跨领域语料、扫描件与加密 PDF、内容变薄告警）。
- 冻结快照：8 个运行时文件 / 78,540 字节 / 聚合 SHA-256 `203b0794…87a426`（见 `docs/05-freeze-record.md`）。
- 两次隔离包 Agent 试用通过（`valid=True`，锚点 204/204 与 181/181）；A/B 对照与语义独立核对见 `docs/09`、`docs/08`。
- 平台提交前验：`trace validate` 通过；`submit --dry-run` 通过（未创建额外 attempt）。见 `docs/07-submission-preflight.md`。
- GitHub 公开链接：<https://github.com/hyci3/paper-structured-notes>，已写入 `submission/GITHUB_URL.txt`。
- 正式提交：attempt `119430`（2026-11-28 15:11 +08:00），得分 **77.3333 / 100**（人工评审，已定分）。
- 第二次提交：attempt `121355`（2026-11-28 19:17 +08:00），包内含跨领域解析修复与语义纪律，得分 **70.3333**（已定分，低于首版）。
- 第三次提交前的诊断与修复见 `docs/10-diagnosis-and-fix.md`：重复实验推翻了"规则压制数值"的初判，改为抬高内容下限（`key_findings` ≥3 条且含关键数值、变薄告警）。

## 示例输出

[examples/note.example.md](examples/note.example.md) 是由 [examples/result.example.json](examples/result.example.json) 渲染出的笔记示例，基于自建合成 PDF，**非真实论文结论，也不是平台正式案例结果**；其 20 条引文锚点可用 `validate_result.py` 复核。

## 常用命令

```bash
python tests/run_tests.py                       # 全量测试
python tools/build_submission.py                # 重建提交副本并校验哈希/大小
python skill/scripts/extract_structure.py --pdf <pdf> --out <prefix>
python skill/scripts/validate_result.py --result <json> --case <case.json> --pages <jsonl> --structure <json>
python skill/scripts/render_note.py --result <json> --out <md>
```

