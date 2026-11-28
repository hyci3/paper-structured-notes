# product-arena-06 — 文献总结与结构化笔记 Skill

Bohrium「Product Arena」赛题 `product-arena-06-6d8cf72b`：创作一个可被 Agent 调用的 Skill，把真实科研论文变成章节对齐、字段齐备、可回链原文、诚实标注不确定性的结构化笔记。

## 目录

- `docs/`：需求契约、Skill 结构、垂直切片计划、环境与材料清单、验收矩阵（规划文档，不进入运行时包）。
- `skill/`：Skill 工作副本（可编辑源码；冻结后即运行时包）。
- `tests/`：开发期测试 fixture 与脚本（不进入运行时包）。
- `submission/`：提交副本（冻结时由 `skill/` 生成，运行时文件逐字节一致 + 说明文档）。

## 状态

- 需求契约已建立；方向待用户确认（工作假设：章节对齐的结构化笔记）。
- 本机环境已探测：git 2.55.0、Python 3.12.14、pdftotext/pdftoppm 26.09.0。
