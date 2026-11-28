# Skill 结构与垂直切片（G1）

## 1. 三个副本与目录

- 工作副本（可编辑源码）：`skill/`（git 管理）。
- 运行时包（冻结、最小）：`skill/` 的冻结快照，只含 SKILL.md + references/ + scripts/ + assets/。
- 提交副本：`submission/` = 运行时包逐字节一致 + README/使用说明/示例；不含 dev 测试与缓存。

仓库根结构：

```
docs/       规划文档（不进入运行时包）
skill/      Skill 工作副本（即运行时包源码）
tests/      开发期测试 fixture 与脚本（不进入运行时包）
submission/ 提交副本（冻结时由 skill/ 生成）
```

## 2. Skill 结构设计

| 文件 | 内容 | 方向相关性 |
|---|---|---|
| SKILL.md | 触发、职责、核心判断、主流程、阶段门、绝对禁令、参考路由；frontmatter 仅 name/description，name=weekly-skill | 主流程无关，schema 部分相关 |
| references/note-schema.md | 笔记 schema 字段字典、锚点格式、状态语义 | 方向相关 |
| references/pdf-parsing.md | pdftotext 逐页提取、页分隔符、双栏/章节识别、降级策略 | 无关 |
| references/uncertainty.md | 未报告/无法判断/冲突的判定与措辞规则 | 无关 |
| scripts/validate_result.py | 校验 result.json（case_id、output_contract 字段、锚点格式、状态枚举），仅 stdlib | 无关 |
| assets/note-template.md | 笔记 Markdown 模板（占位符） | 方向相关 |
| scripts/extract_pdf_text.py（可选） | pdftotext 包装，输出逐页 JSONL，供确定性页索引 | 无关 |

## 3. 垂直切片计划

| # | 切片 | 进入条件 | 正负例 | 测试命令/证据 | 产物 | 退出门 |
|---|---|---|---|---|---|---|
| S1 | 测试基座 | git init、docs 完成 | 合成 fixture（正常/边界/畸形 case.json、锚点格式、状态枚举） | pytest 或脚本发现 | tests/ 骨架 | 发现机制可重复 |
| S2 | 包骨架与能力探测 | S1 | frontmatter 合法；缺字段失败 | 包检查脚本 | skill/SKILL.md 骨架 | name=weekly-skill、引用存在 |
| S3 | 契约与结果生命周期 | S2 | 正常/缺字段/重命名字段失败 | validate_result.py 正负例 | 脚本 + early result | 结构校验通过 |
| S4 | 最小真实端到端 | S3 | 真实 arXiv PDF → 笔记 → result.json | 真实论文解析 | 端到端产物 | 链路打通 |
| S5 | 核心质量 | S4 | 章节对齐/字段齐备/锚点回链/不确定性 | 与基础 Agent 对照 + 人工复核 | 优化后 schema 与参考 | 语义抽查通过 |
| S6 | Agent 上下文工作流 | S5 | 长文分段、预算耗尽游标 | 长文 fixture | 分段流程 | 续接正确 |
| S7 | 健壮性与交付边界 | S6 | 扫描/加密/双栏/超长/非中文；重复运行幂等 | 负例 + 包检查 | 降级路径 + 包清单 | 异常处置确定 |
| S8 | 隔离包 Agent 验收 | S7 | 仅正式包、禁读开发源码 | 代表性/边界/非触发任务 | 试用记录 | Agent 正确使用 |
| S9 | 留出真实案例 | S8 | 未参与调参的真实论文 | 留出论文端到端 | 留出记录 | 通过或回 G4 |
| S10 | 部署与提交 | S9 | 冻结哈希、最终全量门通过 | 无过滤全量测试 + trace validate + dry-run | 提交记录 | 用户授权后提交 |

## 4. 方向假设与回退

方向待用户确认，工作假设见需求契约 §11。若方向变窄，S5 的 schema 只裁剪对应 FR；S1–S4、S6–S10 不变。
