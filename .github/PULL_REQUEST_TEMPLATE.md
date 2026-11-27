<!-- pr tpl:v1 — watermark checked by CI (pr-check). Copy this comment verbatim into the PR body; it never renders. A missing or stale watermark fails the check: it proves you read THIS version of the template. Bump vN on any semantic change. -->

<!-- Global rules:
     - One-screen budget: unfolded delta-carrying lines total <= ~50. Overflow means split the PR or move design detail into a spec.
     - Prose is one paragraph per line (no column-width hard wrapping).
     - Folds are local: place `<details>` inside the section it supplements (never a global appendix). Never fold decisions, claims, or deltas that approval covers.
     - Active voice, concrete over abstract, no emoji, no AI puffery. -->

## 分级

<!-- behavior | mechanical | docs. Floor rule: any diff touching src/, web/src/, pyproject.toml, web/package.json, or CONTEXT.md cannot self-declare mechanical or docs. Short form: mechanical/docs PRs keep only ## 分级 and a one-line ## Capability delta ("无行为增量"); delete every other section. -->

## Capability delta

<!-- Reader anchor: an outcome owner who has not read the diff. State caller-visible behavior in CONTEXT.md domain language (Chinese, one paragraph per line). Keep internal symbol names and file paths in links or a local <details> fold. End with "**Out of scope:** ..." (write "无" if none). Prefer one compact visual (control-flow diff-sketch, shallow file tree, or Mermaid diagram) when clearer than prose. -->

**Out of scope:** <list, or 无>

## Spec delta

<!-- Design commitments added by this PR as numbered choice points with the rejected alternative in parentheses, or write "无":
     1. 异常输入：拒绝并诊断（舍：静默跳过）
     2. 机械变更判定：按 diff 形状设下限（舍：作者自判）
     Do not put document links here; pointers live once in 锚点. -->

<details><summary>设计理由（备选、权衡、实现备注）</summary>

<!-- Optional depth explaining why each choice point landed where it did. -->

</details>

## 锚点

<!-- Pointers to intent documents that existed when this PR opened: issue, spec, grill record, or ADR. Required for behavior PRs. -->

## Merge Danger

<!-- 契约影响: observable breakages outside this tree or across persisted/wire formats (or 无).
     Door: one-way | two-way judged at effect level (reverting a commit does not un-ship published contracts or deleted data).
     Blast radius: one word naming what breaks if wrong. -->

**契约影响:** <list, or 无>

**Door:** <one-way | two-way>

**Blast radius:** <one word>

## 证据

<!-- Carry only verifiable material: (1) a reproducible observation (scenario, outcome, how to repeat), (2) an inspectable invariant/CI constraint, or (3) the isolated code-reading boundary. Raw test counts or "CI green" alone are not evidence. End with the concrete risk line below. -->

**最没把握的：** <one sentence>
