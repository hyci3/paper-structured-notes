# 环境矩阵与真实材料（G2）

## 1. 环境矩阵

| 环境 | 用途 | 已记录事实 | 适用范围 | 不得推断 |
|---|---|---|---|---|
| 开发机 | 编写/局部调试 | Windows 10 10.0.26300 x64；pwsh；git 2.55.0；Python 3.12.14；pdftotext/pdftoppm 26.09.0 | dev/test | 交付环境相同 |
| 测试环境 | 可重复测试 | 同开发机；pip 无第三方 PDF/数值库 | test | — |
| 交付运行时 | 执行正式 Skill | Linux 容器 /app；DeepSeek Harness；工具清单见 environment/resources.yaml（运行时提供） | runtime | 本机工具可用 |
| 平台 CLI | trace/提交 | 尚未探测 playground CLI | 待探测 | dry-run 通过=评分 |

## 2. 能力探测结果（已执行）

- git 2.55.0.windows.5：可用。
- Python 3.12.14：可用。
- pdftotext / pdftoppm 26.09.0：可用。
- pip：无 pdfplumber/PyMuPDF/numpy/matplotlib 等（开发阶段以 pdftotext + Python stdlib 为准）。

## 3. 待执行能力探测

- 真实 arXiv PDF 的 pdftotext 逐页提取（验证页分隔符、双栏、中英文）——G3/S4 前完成。
- 交付运行时能力以 environment/resources.yaml 为准，运行时再核验；Skill 需防御式降级（见 pdf-parsing.md）。
- playground CLI 可用性：G10 前探测 trace validate / dry-run。

## 4. 真实材料清单

| 材料 | 来源 | 标签 | 许可/URL | 用途 | 状态 |
|---|---|---|---|---|---|
| arXiv 论文 A | arXiv 公开 | real_public | 待定（下载时记录） | 开发/调参 | 待下载 |
| arXiv 论文 B | arXiv 公开 | real_public | 待定 | 开发/调参 | 待下载 |
| arXiv 论文 C | arXiv 公开 | real_public | 待定 | 留出（调参前选定并冻结） | 待下载 |
| 合成 fixture | 自建 | synthetic | — | 仅机械验证（章节检测/锚点格式/JSON 校验） | 待建 |
| 平台固定案例 ×3 | 平台 | 隐藏 | 运行时提供 | 正式评测 | blocked（运行时可得） |
| 用户提供材料 | — | real_user_provided | — | — | 无 |

## 5. 留出案例

留出论文 C 必须在调参前选定并冻结，不参与调参/错误分析；发现阻塞缺陷修复后须重跑受影响留出并声明旧结果失效。
