# 论文结构化笔记

> 本文件是 `assets/note-template.md` 渲染模板。`{{...}}` 为占位符，由 Agent 按 `result.json` 填充。示例值仅示意格式，**不是任何真实论文的结论**。

## 元信息

- 标题：{{paper.title}}
- 作者：{{paper.authors}}
- 年份/出处：{{paper.venue_year}}
- 标识：{{paper.identifier}}
- 解析方式：{{sources[0].mode}}（{{sources[0].pages}} 页）

## 论文卡片

| 字段 | 内容 | 锚点 |
|---|---|---|
| 研究问题 | {{paper_card.research_question}} | p.{{...}} |
| 数据 | {{paper_card.data}} | p.{{...}} |
| 方法与条件 | {{paper_card.method}}；前提：{{paper_card.conditions}} | p.{{...}} |
| 主要发现 | {{paper_card.key_findings}} | p.{{...}} |
| 局限 | {{paper_card.limitations}} | p.{{...}} |

## 章节笔记（按原文章节顺序）

### {{sections[i].title}}（p.{{sections[i].page_start}}–{{sections[i].page_end}}）

- 目的：{{sections[i].purpose}}
- 方法：{{sections[i].method}}
- 结果：{{sections[i].results}}
- 结论：{{sections[i].conclusion}}
- 与上一节的承接：{{sections[i].links_to_prev}}

## 知识点

| ID | 术语 | 类型 | 定义 | 锚点 |
|---|---|---|---|---|
| {{kp.id}} | {{kp.term}} | {{kp.type}} | {{kp.definition}} | p.{{...}} |

## 不确定性

- 未报告：{{uncertainty.not_reported}}
- 无法判断：{{uncertainty.cannot_determine}}
- 冲突：{{uncertainty.conflicts}}

## 运行状态

- status：{{status}}
- 说明：{{status_reason}}
- 语义复核：{{semantic_validation}}
