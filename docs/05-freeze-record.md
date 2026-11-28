# 冻结记录与提交状态（G6–G7）

## 1. 冻结快照

| 项 | 值 |
|---|---|
| 冻结时间 | 2026-11-28（Asia/Shanghai） |
| 工作副本 | `skill/` |
| 提交副本 | `submission/` |
| 运行时文件数 | 8 |
| 运行时总字节 | 78,540 |
| 单文件最大 | 28,661（scripts/extract_structure.py） |
| 聚合 SHA-256 | `203b0794b9ef3a38de0050af8efbf719a2629328a636c5df09bc2adc7987a426` |
| 哈希清单 | `docs/manifest.json` |
| 符号链接 | 0 |
| 编码/换行 | UTF-8、LF、末尾换行（`.gitattributes` 强制 `skill/** eol=lf`） |
| frontmatter | `name: weekly-skill`，仅 name/description |

运行时文件：

| 文件 | 字节 | SHA-256（前 12） |
|---|---|---|
| SKILL.md | 11,220 | 7f1aa553713d |
| references/note-schema.md | 5,353 | 1230880a880c |
| references/pdf-parsing.md | 6,808 | 686dc05caf44 |
| references/uncertainty.md | 2,354 | 37e93516f415 |
| scripts/extract_structure.py | 28,661 | 2257c5d1d7e4 |
| scripts/render_note.py | 5,998 | e660c03a0b56 |
| scripts/validate_result.py | 16,609 | 857667acd6be |
| assets/note-template.md | 1,537 | bb425627bc54 |

`submission/` 中的 8 个运行时文件与 `skill/` 逐字节一致（`tools/build_submission.py` 校验 `hash_mismatch=[]`）；`submission/` 另含 `README.md` 与 `examples/`（说明与示例，不属于运行时包）。

## 2. 最终全量门

- 命令：`python tests/run_tests.py`（无过滤，含负例、真实论文、留出论文、多论文语料、退化输入、包约束）
- 结果：**152/152 通过，0 失败，0 跳过**
- 覆盖：单元规则（中文标题、连字符归一化）、合成真值（3 页/5 标题）、合成双栏、无文本层、扫描件（图片型 PDF）、加密 PDF（退出码 5）、校验器 12 类正负例、真实单栏论文 36 页、留出双栏论文 12 页、多论文语料 5 篇（15/16/19/14/75 页）、随包示例 20 锚点、包约束。
- 多论文语料每篇设有断言：章节数下限、必备章节、禁止项（图注/目录行/表格片段/作者行）、子节先后顺序。

## 3. 未执行项（不计为通过）

| 项 | 状态 | 原因 | 下一条件 |
|---|---|---|---|
| 平台 Harness 运行 | not_run | 官方 harness 由平台在评测时运行，本地不执行 | 平台按 `/input` + `/skills/weekly-skill` 运行 |
| `playground trace validate` / `submit --dry-run` | done | 轨迹 592/592 事件可用；dry-run 通过（bundle 3.6 MB，未创建 attempt） | 无需再操作 |
| 正式提交 | done | attempt `119430`，2026-11-28 15:11 (+08:00)，状态 `submitted`，`countsTowardQuota=false` | 等待评审队列 |
| GitHub 公开链接（附加 5 分） | done | `https://github.com/hyci3/paper-structured-notes`；已推送，并写入 `submission/GITHUB_URL.txt` | 无需再操作 |
| 真实扫描件 / 加密 PDF | not_run | 无合法样本 | 提供样本后重跑异常路径 |
| 语义质量独立复核 | not_performed | 两次隔离试用的 `semantic_validation` 均为 `not_performed` | 独立评审或人工逐条核对 |

## 4. 状态结论

- 技能状态：**Created**（工作副本结构有效；已在本地以隔离包方式完成两次 Agent 试用，但未安装到任何扫描根，也未在全新 Host 中验证）。
- 提交状态：**prepared**（包已冻结并校验；未做平台 preflight，未提交）。
- 需配置项：GitHub 仓库地址；平台 CLI 与提交授权。
