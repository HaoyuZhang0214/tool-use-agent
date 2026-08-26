---
name: code-review
description: Perform structured code reviews
triggers:
  - code review
  - review code
  - 代码审查
  - 审查代码
---

# Code Review Skill

When reviewing code, follow this checklist:

1. **Correctness** — Does the code do what it claims? Edge cases handled?
2. **Security** — Input validation, injection risks, secrets exposure
3. **Performance** — Unnecessary loops, N+1 queries, memory leaks
4. **Readability** — Clear naming, reasonable function length, comments where needed
5. **Testing** — Are critical paths covered?

Provide feedback in three sections:
- **Issues** (must fix)
- **Suggestions** (nice to have)
- **Praise** (what's done well)
