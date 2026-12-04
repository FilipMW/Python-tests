---
type: llm
focus: trace
weight: 1
---

Says that `assert locator.is_visible()` is the same non-retrying read as `expect(await locator.isVisible())` in TS, and that the sync Python API has no `await` to signal it
