---
type: llm
focus: trace
weight: 1
---

Flags that test_bad_card cannot fail (its `assert False` is caught by `except Exception: pass`) and suggests asserting the response status directly or `pytest.raises`
