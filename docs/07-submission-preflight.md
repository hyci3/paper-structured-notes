# 提交前验（第 4 步）执行记录

## 1. 环境与账号状态

| 项 | 值 |
|---|---|
| CLI | `@paper2arm/playground-cli@0.1.58` |
| 认证 | 已登录（CLI 凭证有效），`api_base=https://play.bohrium.com/api` |
| 赛题 | `product-arena-06-6d8cf72b`，`status=open`，`ARMI:2611.000028v6` |
| 官方评分方式 | `scoring.strategy = human_review_only`（"No automated scoring; reviewers grade attempts manually."），0–100 分 |
| 本题历史 attempt | 0（`attempt list` 中 8 条记录均属兄弟赛题） |

## 2. 官方任务书的硬约束（`task download` 得到）

- 运行时：`/app/submission/SKILL.md`；评测方安装到 `/skills/weekly-skill`；输入 `/input/case.json` + `task.md`；产物 `/app/output`，含 `result.json`、全部 `output_contract` 字段与 `case_id`。
- 预算：64 次模型请求 / 900 秒 / 每次响应 16384 token；3 案例 × 3 次重复。
- Skill 资源上限：≤50 个 UTF-8 文本文件、单文件 ≤500 KB、合计 ≤2 MB、无符号链接。
- 轨迹：实际 native trace 由平台记录；参赛方不得编造分数或轨迹。
- GitHub 链接：要求在提交目录根放置 `GITHUB_URL.txt`，第一行为链接，第二行可选作品相对路径。

## 3. 安装态自检

| 检查 | 方法 | 结果 |
|---|---|---|
| 安装态可用性 | `submission/` 四项复制到 `skills/weekly-skill/`，按安装路径运行 | `extract_exit=0`，`mode=hybrid`，6 页 6 节 |
| 结果校验 | 用打包内 `validate_result.py` 校验既有真实结果 | `valid=True`，6 契约字段，181/181 锚点 |
| 绝对路径依赖 | 扫描 `*.md`/`*.py` 中盘符与 home 路径 | 0 处 |
| 包体积 | `submission/` 全量统计 | 14 文件 / 86,284 B / 单文件最大 25,272 B / 0 符号链接 |

## 4. 轨迹导出与校验

本机没有任何 Codex/Claude Code/OpenCode 会话文件；原始日志里的 `~/.zcode/cli/rollout/*.jsonl` 经核对与本工作无关（75 行中 0 次出现本题字符串），且 `trace validate` 判定 `77 events / 0 usable`，不能使用。

真实记录位于 `~/.bohrium/brain.db`（SQLite）：`sessions` / `runs` / `events` 三表保存会话、轮次与全部事件（`system/message`、`user/message`、`assistant/message`、`tool/call`、`tool/result`）。本次会话 id `c74241d3-1db0-4bfa-b0d7-5487cfb01f9e`，5 个 run 与对话轮次一一对应（拉取指南 / 继续 / 多论文测试 / 交前先验 / 本次提问）。

导出工具：`tools/export_trace.py`（只读连接，按 `seq` 顺序输出 conversation-record JSONL，角色为 system / user / assistant / tool）。忠实导出，不做改写；仅当单条工具输出超过阈值（默认 20,000 字符）时截断并写入 `…[truncated N chars]` 标记。

| 项 | 值 |
|---|---|
| 输出 | `tests/.work/trace/session.jsonl` |
| 行数 / 角色 | 543 行：system 1、user 10、assistant 226、tool 306 |
| 截断 | 0 条 |
| `trace validate` | `jsonl_events=543, usable_events=543, valid=true` |

## 5. dry-run 打包与校验

```bash
playground submit --challenge-id product-arena-06-6d8cf72b \
  --outputs submission --skill submission \
  --trace tests/.work/trace/session.jsonl \
  --model "dsflash-high+dspro-high" --harness scimaster --dry-run
```

| 项 | 值 |
|---|---|
| 状态 | `status=dry_run`（未创建 attempt，未占提交次数） |
| bundle | `playground-arm.zip`，3,355,788 B，SHA-256 `617251fe…d422a89` |
| 内容 | 56 项：`outputs/` 与 `results/`（各 14）、`skills/`（15）、`traces/`、`native_trace/`、`raw_messages.jsonl`、`Dockerfile`、`src/reproduce.py`、`requirements.txt`、`characterization.json` |
| `trace_steps` | 543（全部事件被解析为轨迹步骤） |
| 自动探测的元数据 | 曾把 harness 误判为 `opencode`、model 记为 `unknown` |
| 显式声明后 | `model=dsflash-high+dspro-high`、`harness=scimaster`，`model_source=declared`、`harness_source=declared` |

### 5.1 优化后复验（同一会话继续，轨迹更新）

按题面第 4 步重跑两道验证，用的是**当前会话** `c74241d3` 的真实轨迹：

```bash
playground trace validate --trace tests/.work/trace/session-current.jsonl
playground submit --challenge-id product-arena-06-6d8cf72b --outputs submission --skill submission \
  --trace tests/.work/trace/session-current.jsonl \
  --model "dsflash-high+dspro-high" --harness scimaster --dry-run
```

| 项 | 值 |
|---|---|
| 轨迹导出 | 927 行：tool 505、其余为 system/user/assistant；截断 0 条 |
| `trace validate` | `jsonl_events=927, usable_events=927, valid=true` |
| dry-run 状态 | `status=dry_run`，`attempt_id` 为空（未占提交次数） |
| bundle | 5,133,131 B，SHA-256 `dab7062be27c72ad43ebd1abc8f1de5bb553bcf40c611808dd39efb6058c8f9c` |
| `trace_steps` | 927 |
| 产物 | 15 项，全部位于 `outputs/`（含 `GITHUB_URL.txt`、`SKILL.md`、references、scripts、examples） |
| 技能 | `skills/manifest.json` 已随包收录 |
| 告警 | `warnings: none` |

bundle 由 4.59 MB 增至 5.13 MB，增量来自轨迹本身（793→927 步），与运行时文件体积无关。

模型分布（`assistant/message.source`）：`scix/dsflash-high` 209 次、`scix/dspro-high` 13 次，故声明为二者组合而非单一模型名。

## 6. 交付材料状态

| 材料 | 状态 |
|---|---|
| Skill 本体（`submission/SKILL.md` + references/scripts/assets） | 已就位，8 个运行时文件 / 61,930 B，哈希一致 |
| 使用与方法说明（`submission/README.md`） | 已就位 |
| 最小调用示例（`submission/examples/`） | 已就位，示意输出已标注为示例 |
| `GITHUB_URL.txt` | 已就位：`https://github.com/hyci3/paper-structured-notes` |

## 7. 正式提交（已执行）

```bash
playground submit --challenge-id product-arena-06-6d8cf72b \
  --outputs submission --skill submission \
  --trace tests/.work/trace/session.jsonl \
  --model "dsflash-high+dspro-high" --harness scimaster
```

| 项 | 值 |
|---|---|
| attempt id | `119430` |
| 提交时间 | 2026-11-28 15:11 (+08:00) |
| 状态 | `submitted`；`scoringState.state=queued`，`scoreIsFinal=false` |
| bundle SHA-256 | `190b361a26768b70a46b18684a489c8236b2bbd717a93b14d9ca31b689072817` |
| 轨迹 | 592 / 592 事件可用；`raw_messages` 已上传（`traces/119430/raw_messages.jsonl`） |
| 额度 | `countsTowardQuota=false` |
| 查看 | `playground status --attempt-id 119430`；页面 <https://play.bohrium.com/#challenge/product-arena-06-6d8cf72b> |

### 7.1 第二次提交（优化后的包）

`119430` 定分 77.3333 之后，跨领域修复、校验指标与语义纪律进入包，按用户指示重新提交，形成**独立的新记录**（不覆盖 `119430`）：

```bash
playground submit --challenge-id product-arena-06-6d8cf72b --outputs submission --skill submission \
  --trace tests/.work/trace/session-current.jsonl \
  --model "dsflash-high+dspro-high" --harness scimaster
```

| 项 | 值 |
|---|---|
| attempt id | `121355` |
| 提交时间 | 2026-11-28 19:17 (+08:00) |
| 状态 | `submitted`；`scoringState.state=queued`，队列位次 3245，`scoreIsFinal=false` |
| bundle | 5,133,131 B / 59 项，SHA-256 `f29bfc19…f32c4f7` |
| native trace | 1,187,316 B，SHA-256 `0c198f35…5fd8c0aa`，927 步 |
| 包内技能 | 1 项，`skills/submission/SKILL.md`（15 文件 / 100,739 B）；`SKILL.md` 的 frontmatter 名仍为 `weekly-skill` |
| 额度 | `countsTowardQuota=false` |
| 相对 `119430` 的变化 | 解析器跨领域修复（同字号加粗标题、罗马数字编号、行内粗体标题、small-caps 前置修复）、校验器三项指标、语义纪律六条、QUICKSTART/FAQ、148 项测试 |

**包在同一 attempt 内不可替换**：发现包内技能目录名取自 `--skill` 参数 basename（`submission`）后，尝试用 `--attempt-id 121355 --bundle <修正包>` 重传，服务端返回 `HTTP 409 submission_conflict: This attempt already has a different submission`。题面写明"评测方把 Skill 安装到 `/skills/weekly-skill`"，安装路径由评测方固定、且 frontmatter 名一致，故按原包保留该记录；如需让包内目录名与之一致，只能新建 attempt。

### 7.2 第三次提交（收紧内容下限）

121355 定分 70.3333 后，按 docs/10-diagnosis-and-fix.md 的诊断提高内容下限，再提交一次：

| 项 | 值 |
|---|---|
| attempt id | `122570` |
| 提交时间 | 2026-11-28 23:00 (+08:00) |
| 状态 | `submitted`；`scoringState.state=queued`，`scoreIsFinal=false` |
| bundle | 5,869,432 B，SHA-256 `8debefc8…0748a4`（dry-run 另构建为 `45249b13…`，每次构建含时间戳） |
| 轨迹 | 1,113 / 1,113 事件可用（`trace validate` 通过） |
| 包内技能 | `skills/submission/SKILL.md`，8 个运行时文件 / 78,540 B |
| 额度 | `countsTowardQuota=false` |
| 相对 `121355` 的变化 | `key_findings` 内容下限（≥3 条、含关键数值）、第 3 条改为双向约束、变薄告警与 `key_findings_chars`/`material_digits` 指标、152 项测试 |

## 8. 结论

- 第 4 步的两项检查全部通过：轨迹可读（首次 592/592，优化后复验 927/927），打包与校验通过（`status=dry_run`，`warnings: none`，均未创建 attempt）。
- 交付材料齐备：Skill、说明、示例、GitHub 链接均已就位；包在安装态下可运行，体积与文件数合规，无绝对路径依赖。
- 已按授权正式提交，attempt `119430` 进入评审队列并定分 77.3333（人工评审）。
- 优化后（解析器跨领域修复、校验指标、语义纪律）两个 dry-run 均通过；随后按用户指示以新包提交 attempt `121355`（定分 70.3333），再按 `docs/10` 的诊断为内容下限补强后提交 attempt `122570`（queued）。
- 三次提交的 `countsTowardQuota` 均为 `false`；`119430` 与 `121355` 已定分，`122570` 等待评审。
