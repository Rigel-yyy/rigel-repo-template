---
name: 问题、需求或讨论
description: 使用共用模板记录议题；类型与路由由标签表达
labels: [needs-triage]
---

<!-- issue tpl:v1 -->
<!-- Copy the watermark comment above verbatim as the first line of the issue body. Bump vN on any semantic schema change. -->
<!-- Authoring rules

The core example carries the requirement. It answers "what does this issue add or change, and what must hold?" rather than "how will we verify it?".

Choose the expression by request kind:
- New capability or design problem: target code and expected result, or the object/contract structure (`classDiagram` / Markdown table) comparing before and after.
- Behavior defect: smallest scenario with actual and expected side by side.
- Concurrency, state, or flow: a compact Mermaid sequence, flow, or state diagram.
- Geometry or UI: an uploaded image attachment if needed.

Rules:
- Open `期望结果与范围` with ONE core example before any bullet constraints.
- Describe stable, observable behavior; do not pin internal line numbers, throwaway scripts, or undecided storage layouts.
- Write rendered prose in Chinese for an outcome owner, one paragraph per line (no hard column wrapping).
- Express Type and Routing strictly through labels (`bug`/`enhancement`/`question`, `needs-triage`); never duplicate them in the body.
- State uncertainty explicitly in one line instead of fabricating requirements, root causes, or decisions.
- If no example fits, say so in one line and let concise prose stand.
-->

<!-- Model body (enhancement): copy the shape, not the content.

## 议题与背景

`tool convert` 目前一次只处理单个输入文件，批量目录只能由调用方循环，单项失败时无法分辨来源。

## 期望结果与范围

让 `tool convert` 接受目录输入，并为每个输入产出独立结果；批次退出码由各项结果汇总。

```mermaid
classDiagram
    class BatchResult {
        +ItemResult[] items
        +int exit_code
        +list failed_items
    }
    class ItemResult {
        +status
        +diagnostic
        +output_path
    }
    BatchResult *-- ItemResult
```

- 每个输入项独立成功或失败，互不影响。
- 单项失败不阻断其余项；批次退出码非零并列出失败项。
- 验收：目录含 1 个合法项与 1 个非法项时，批次退出码非零，合法项产物存在，非法项输出可定位诊断。

本单不包含：并行执行、重试与断点续跑。

## 讨论与依据

沿用现有单项转换的诊断结构（相关 PR 或文档链接）。
-->

## 议题与背景

<!-- One to three sentences on what prompted this issue, why it matters, and supporting evidence. Distinguish observations from suspected causes. Do not design the solution here. -->

## 期望结果与范围

<!-- Lead with the core example. Follow with short behavioral constraints, explicit exclusions ("本单不包含：..."), and a one-line behavioral acceptance criterion. -->

## 讨论与依据

<!-- Current understanding, open questions, and links with context explaining how each link relates. May be empty at filing. -->
