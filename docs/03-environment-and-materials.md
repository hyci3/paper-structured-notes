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

- 交付运行时能力以 environment/resources.yaml 为准，运行时再核验；Skill 需防御式降级（见 pdf-parsing.md）。
- playground CLI 可用性：G10 前探测 trace validate / dry-run。

## 2.1 真实 PDF 探测结果（已执行）

- 样本：arXiv:2203.15556（Chinchilla），6,004,349 字节，36 页，A4，未加密，`%PDF-1.5`。
- `pdftotext -layout -enc UTF-8`：156,367 字符，36 个换页符，与 `pdfinfo` 页数一致。
- `pdftohtml -xml -i -q`：每页含字号/坐标；`fontspec` 按页增量声明、字体 id 全局共享（脚本按文档累积字体表）。
- 章节识别：字体模式与文本模式均得到相同的 21 个真实章节（1–6、References、Appendix，含 4.2.1–4.2.7）；零误报（图轴标签、脚注、表格行、交叉引用均被排除）。
- 双栏：合成双栏 PDF（每页 50 个文本元素）先左栏后右栏，无行内混排。
- 无文本层：合成空白页触发 "no text layer" 告警。
- 网络：开发沙箱 shell 的 schannel 无凭据（curl 35）；Python urllib 可用，分块流式下载成功（整块 read 会卡住）。

## 4. 真实材料清单

| 材料 | 来源 | 标签 | 许可/URL | 用途 | 状态 |
|---|---|---|---|---|---|
| arXiv:2203.15556（Chinchilla） | arXiv 公开 | real_public | https://arxiv.org/pdf/2203.15556 | 开发/调参 | 已用（36 页） |
| arXiv:1512.03385（ResNet） | arXiv 公开 | real_public | https://arxiv.org/pdf/1512.03385 | 留出（调参后引入） | 已用（12 页，双栏） |
| 合成 fixture ×3 | 自建 | synthetic | — | 仅机械验证 | 已建（基础/双栏/空白） |
| 平台固定案例 ×3 | 平台 | 隐藏 | 运行时提供 | 正式评测 | blocked（运行时可得） |
| 用户提供材料 | — | real_user_provided | — | — | 无 |

## 5. 留出案例

ResNet 在开发完成后才引入，未参与调参；它暴露了 CVPR 双栏的合并行问题，修复后 13 个章节全部命中、顺序正确、首页阅读顺序正确。若后续再修解析逻辑，须重跑其条件测试。
