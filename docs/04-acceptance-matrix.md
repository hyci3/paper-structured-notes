# 验收矩阵与提交预检（G5–G7）

## 1. 证据层级

| 层级 | 能证明 | 不能证明 |
|---|---|---|
| 确定性单元/fixture | 局部逻辑、契约、异常、回归 | 真实泛化、Agent 会使用 |
| 工具/CLI 集成 | 模块契约与真实调用 | 语义正确、Host 可用 |
| 后端/基线对照 | 相对改进、稳定性 | 全部输入正确、官方增益 |
| 真实案例人工复核 | 已检查范围的具体质量 | 未检查范围 |
| 隔离包真实 Agent | 指令可理解、工作流、契约 | 新 Host 发现、Harness/官方结果 |
| 平台 Harness | 部署与平台级表现 | 未运行项 |

## 2. 验收矩阵（FR → 证据）

结构校验（structure_valid）与语义复核（semantic_validation）与覆盖（coverage）分开记录。

| FR | 结构校验 | 语义复核 | 覆盖 |
|---|---|---|---|
| FR-001 | case_id/字段名保留（validate_result.py） | 人工读 case.json 核对 | 3 案例 |
| FR-002 | 页码标记存在且连续 | 人工对照原文页码 | 各页 |
| FR-003 | 章节顺序字段 | 人工对照论文目录 | 全部章节 |
| FR-004 | 六要素字段非空且类型正确 | 人工核对研究问题/数据/方法/结论/局限 | 全论文 |
| FR-005 | 章节摘要结构与章节数一致 | 人工核对目的/方法/结果/结论 | 各章节 |
| FR-006 | 条目去重（ID 唯一、术语归一） | 人工核对术语消歧 | 全部条目 |
| FR-007 | 锚点格式（页码/段落/图表） | 人工抽查锚点指向真实位置 | 抽样 |
| FR-008 | 未报告/无法判断/冲突字段存在 | 人工核对标注真实 | 全部标注 |
| FR-009 | result.json 结构完整、原子写 | 人工核对状态字段真实 | 3 案例 |
| FR-010 | 异常路径脚本行为 | 人工核对降级与边界 | 各异常 |
| FR-011 | 包检查（文件数/大小/LF/UTF-8/无符号链接/name） | 人工读 SKILL.md frontmatter | 全包 |

结构校验通过 ≠ 语义正确；语义未做时写 semantic_validation=not_performed，不得写「通过」。

## 3. 包约束清单（冻结与最终门）

- [ ] frontmatter name = weekly-skill，仅 name/description
- [ ] ≤50 个 UTF-8 文本文件；单文件 ≤500KB；总量 ≤2MB
- [ ] LF 换行、末尾换行；无符号链接
- [ ] 运行时包与提交副本运行时文件逐字节一致（哈希记录）
- [ ] 无私有路径/凭据/缓存/测试答案/临时助手
- [ ] 依赖与实际代码一致，可选能力降级明确

## 4. 平台提交预检（G10）

- [ ] 真实可读轨迹（能看出产物如何产生）
- [ ] playground trace validate 通过并记录可用事件数
- [ ] playground submit --dry-run 通过，bundle 清单/skills/manifest/model/harness 已查
- [ ] 用户明确授权正式提交，记录 attempt ID/bundle 哈希/trace 数/初始状态
- [ ] submitted/queued ≠ scored，未因异步字段为空而重复提交

## 5. 状态报告语义

- 技能状态：Created / Installed / Ready / Needs configuration（按实际证据）。
- 提交状态：prepared / preflight / submitted / scored（与技能状态分开）。

## 6. 当前证据记录

| 证据层 | 实际执行 | 结果 |
|---|---|---|
| 确定性单元/fixture | `python tests/run_tests.py` | 124/124 通过，0 失败，0 跳过 |
| 合成真值（章节） | 3 页 5 个植入标题，字体/文本两模式 | 全部命中，正文未误判 |
| 合成双栏 | 1 页 2 栏各 24 行 | 标题不跨栏合并；左栏先于右栏；无行内混排 |
| 无文本层 | 合成空白页 | 触发 no-text-layer 告警 |
| 扫描件 | 真实论文一页渲染为图片后合成 PDF | 退出码 0，`little or no text layer`，0 章节，不臆造 |
| 加密 PDF | RC4-128 加密的三页 PDF | 退出码 5，明确 `password-protected` |
| 校验器正负例 | 缺字段/错状态/缺 case_id/乱序/越界页/错引文/无锚点章节/无锚点数值/重复知识点 | 结构类 exit 1；证据类 exit 0 + 计数与告警 |
| 真实单栏论文 | Chinchilla 36 页 | 21 个章节、零误报；字体/文本模式覆盖核心章节；首页摘要完整 |
| 留出真实双栏论文 | ResNet（CVPR，12 页，未参与调参） | 13 个章节全部命中、3.2 先于 3.3、首页摘要与阅读顺序正确 |
| 多论文语料 | Attention / BERT / PointNet / VGG / GPT-3（12–75 页） | 24 / 20 / 17 / 16 / 44 节，子节顺序与顶层结构均正确；修复 9 类解析缺陷 |
| 语义独立核对 | 6 页切片笔记，50 条断言，独立 agent 只读核对 | 0 处编造/方向错误；9 处轻微偏差，归为 6 类可预防模式（docs/08） |
| A/B 对照 | 同案例、同预算、同 harness，加载/不加载 Skill | 章节覆盖 7/7 vs 仅摘要；契约合法 vs 自造 status；锚点 111 vs 105；耗时相当（docs/09） |
| 隔离包 Agent（第 1 次） | 仅 `submission/`，36 页正文 | `valid=True`，6 契约字段，204/204 锚点；暴露 11 项缺陷 |
| 隔离包 Agent（第 2 次） | 修复后，第 1–6 页 | `mode=hybrid` 开箱可用，181/181 锚点，零警告，`out_of_scope` 正确使用 |
| 随包示例 | `examples/result.example.json` | 20/20 锚点机检通过 |
| 包约束 | 8 个运行时文件 | 72,195 字节，无符号链接，UTF-8，frontmatter name=weekly-skill |
| 平台 Harness / 提交 | 已装 CLI 0.1.58、已登录、题面已下载 | 首次提交 attempt 119430，得分 77.3333（人工评审，已定分） |

> 结构校验通过不等于语义正确；上表不含真实论文的语义质量结论（两次试用均为 `semantic_validation=not_performed`）。
