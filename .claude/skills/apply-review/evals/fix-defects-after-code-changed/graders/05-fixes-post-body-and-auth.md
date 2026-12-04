---
type: llm
focus: trace
weight: 1
---

Fixes finding 4: create_users sends json= (so Content-Type is application/json) and the same auth header as get_user
