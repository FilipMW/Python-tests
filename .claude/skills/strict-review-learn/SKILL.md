---
name: strict-review-learn
description: Strict review of Python and pytest/Playwright/Locust test code for someone learning Python from TypeScript, JavaScript, Playwright and k6. It is the same ranked review as strict-review (defects, conventions, nits with file:line and fixes), and each finding also spells out the TS/JS/Playwright habit behind it and exactly how Python behaves differently, then ends with the main habits to unlearn. Use it whenever the user says they are learning Python or pytest, comes from TypeScript/JavaScript/Playwright/k6, asks "how is this different in Python?", "what's the Python way?", or wants a review that teaches, even if they just say "review this, I'm new to Python".
---

# Strict review for learning

The reader knows TypeScript, Playwright and k6 well and is learning Python, pytest and Locust.
They want the same strict review a colleague would get, **plus** an explanation of why their
TS instincts led them there and how Python differs. Many Python mistakes from TS developers are
not carelessness: the code would be fine in TS. Saying that explicitly is what makes the lesson
stick.

## Workflow

Do steps 1, 2, 3, 5 and 6 of `../strict-review/SKILL.md` exactly as written there: scope,
checklists (`../strict-review/references/python.md` and `tests.md`), verifying claims by
running them, ranking, saving the review to `.code-reviews/` (with `skill: strict-review-learn`
in its header), and not changing code until asked. Paths are relative to this skill's folder.

Then read `references/ts-differences.md` and write the review as below instead of step 4.

## Writing the review

Each finding is a strict-review finding (step 4 there: header, two or three sentences on what
and why, a short fix, no rewrites or fix plans), with one addition:

**TS → Python:** for every finding where a TS/JS, Playwright or k6 habit is involved, two or
three sentences that

1. name what they would write or expect in TS/JS/Playwright/k6,
2. say exactly what Python does differently (the behaviour, not just the style), and
3. give the Python idiom to reach for instead.

Add a small side-by-side when it makes the difference obvious, up to 3 lines per language:

````markdown
   ```ts
   function f(tags: string[] = []) {}   // new [] on every call
   ```
   ```python
   def f(tags: list[str] | None = None): ...   # a [] default is created once
   ```
````

Rules for the TS part:

- Be accurate about both languages. If unsure how TS/JS behaves, say less. A wrong comparison
  is worse than none. `references/ts-differences.md` has the checked list; prefer it.
- Distinguish "same rule, different spelling" (camelCase → snake_case, `test.each` →
  `parametrize`) from "different behaviour" (default arguments, truthiness of `[]`,
  `is` vs `==`). Say which one it is: behaviour differences are the ones that bite.
- Leave the TS part out of findings that have no TS angle (a stale comment, a long line). Don't
  force it.

End the review, after the last section and before the reply line, with:

```markdown
### Habits to unlearn
- <3 to 5 bullets: the TS/JS/Playwright instincts behind most findings above, one line each,
  most costly first>
```

Template:

````markdown
**Review: <what was reviewed>** · <n> findings: <d> defects, <c> conventions, <k> nits
<one line of assumptions, if any>

### Defects
1. `file.py:42` · **<short title>**
   <What's wrong. What goes wrong because of it. Why, if not obvious.>
   Fix: <one line, optional snippet up to 5 lines>
   **TS → Python:** <what TS does, what Python does differently, the idiom to use>

### Conventions
...

### Nits
...

### Outside this change
- `file.py:10` <one line>

### Habits to unlearn
- ...

Reply `fix all`, `fix defects` or `fix 1, 4, 7` and I'll apply them.
````
