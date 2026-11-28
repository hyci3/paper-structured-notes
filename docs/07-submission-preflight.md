# 提交前验（第 4 步）执行记录

## 1. 环境与账号状态

| 项 | 值 |
|---|---|
| CLI | `@paper2arm/playground-cli@0.1.58` |
| 认证 | 已登录：胡毅超（user id 1564512），`api_base=https://play.bohrium.com/api` |
| 赛题 | `product-arena-06-6d8cf72b`，`status=open`，`ARMI:2611.000028v6` |
| 官方评分方式 | `scoring.strategy = human_review_only`（"No automated scoring; reviewers grade attempts manually."），0–100 分 |
| 本题历史 attempt | 0（`attempt list` 中 8 条记录均属兄弟赛题） |

## 2. 官方任务书的硬约束（`task download` 得到，比网页版更权威）

- 运行时：`/app/submission/SKILL.md`；评测方安装到 `/skills/weekly-skill`；输入 `/input/case.json` + `task.md`；产物 `/app/output`，含 `result.json`、全部 `output_contract` 字段与 `case_id`。
- 预算：64 次模型请求 / 900 秒 / 每次响应 16384 token；3 案例 × 3 次重复。
- Skill 资源上限：≤50 个 UTF-8 文本文件、单文件 ≤500 KB、合计 ≤2 MB、无符号链接。
- **轨迹**："Model, source/case versions, runtime, budgets and actual native traces are recorded by the platform; do not invent benchmark scores."
- **GitHub 链接**：要求在提交目录根路径放置 `GITHUB_URL.txt`，第一行写链接，第二行可选作品相对路径；评审需在未登录状态可打开。

## 3. 本地可执行的检查（已跑）

| 检查 | 方法 | 结果 |
|---|---|---|
| 安装态可用性 | 把 `submission/` 的 4 项复制到 `skills/weekly-skill/`，以安装路径运行脚本 | `extract_exit=0`，`mode=hybrid`，6 页 6 节 |
| 结果校验 | 用打包内的 `validate_result.py` 校验既有真实结果 | `valid=True`，6 契约字段，181/181 锚点 |
| 绝对路径依赖 | 扫描 `*.md`/`*.py` 中的盘符与 home 路径 | 0 处 |
| 包体积 | `submission/` 全量统计 | 14 文件 / 86,284 B / 单文件最大 25,272 B / 0 符号链接，均在限内 |
| `task preflight` | 对下载的任务目录执行 | 不适用：该校验面向出题方打包格式（harbor 布局），4 项 error 属预期 |

## 4. 被阻断的两条命令（原样输出）

**`playground trace validate`**：本机唯一的近期 JSONL 为 `~/.zcode/cli/rollout/model-io-sess_d41e1173-*.jsonl`（33.3 MB，模型 I/O 遥测）。

```json
{"path": "...model-io-sess_d41e1173...jsonl", "format": "jsonl",
 "jsonl_events": 77, "usable_events": 0, "valid": false}
```

该文件 75 行中 0 次出现本题或本次工作的字符串（`weekly-skill`、`product-arena-06`），确认是**本机另一个无关会话**，不能作为轨迹；其格式（模型请求/响应记录）也不在 CLI 接受的三种格式内。

**`playground submit --dry-run`**：缺少轨迹时在打包前即被拦截。

```text
error: no agent trace was found automatically.
A trajectory is REQUIRED for every agent submission.
exit=1
```

执行后 `attempt list` 中本题仍为 0 条，确认 **dry-run 未创建 attempt、未占用提交次数**。

## 5. 缺件

| 缺件 | 影响 | 解除条件 |
|---|---|---|
| 真实 agent 轨迹（native session JSONL / conversation-record JSONL / `{"steps":[...]}`） | `trace validate` 与 `submit` 均被阻断 | 用支持格式的 agent（Codex / Claude Code / OpenCode / 官方 DeepSeek Harness）在本题案例上真实运行一次，取其 session 文件 |
| `GITHUB_URL.txt` | 附加 5 分无法获得；交付要求未满足 | 提供公开仓库 URL |

CLI 明确禁止伪造轨迹（"Never fabricate a trajectory"），因此未用开发期日志拼接或改写生成轨迹文件。

## 6. 拿到轨迹后的执行序列

```bash
# 1) 校验轨迹可读
playground trace validate --trace <session.jsonl>

# 2) 打包 + 校验（不占提交次数）
playground submit --challenge-id product-arena-06-6d8cf72b \
  --outputs submission --skill submission \
  --trace <session.jsonl> --dry-run

# 3) 正式提交（消耗 1 次）
playground submit --challenge-id product-arena-06-6d8cf72b \
  --outputs submission --skill submission \
  --trace <session.jsonl> --model <MODEL> --harness <HARNESS>
```

## 7. 结论

- 包本身在"安装态"下可运行、可校验，体积与文件数合规，无绝对路径依赖。
- 第 4 步的两条命令**均被同一前置条件阻断**：没有本次工作的真实会话轨迹。这是外部条件缺失，不是包缺陷。
- 在缺轨迹的情况下仍强行提交，只可能靠伪造轨迹，违反 CLI 与任务书两条明文规定，故未执行。
