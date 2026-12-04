---
name: apply-review
description: Applies the findings of a saved strict-review / strict-review-learn review (`.code-reviews/*.md`) to the code. It fixes exactly the findings the user picks, asks whether to include the nits when the user didn't say, asks the user before guessing whenever a fix needs a decision or facts the code doesn't hold, runs the tests, and records what was done in the review file. Use it whenever the user replies to a review with "fix all", "fix defects", "fix 1, 4, 7", "fix nits", "apply the review", "implement the findings", "fix the rest", or otherwise asks to act on a code review, even in a new session where the review is only on disk.
---

# Apply a review

The user has read a review and wants it acted on. They will read the diff, so the change must
be exactly what they picked, and nothing they didn't. A guessed fix is worse than an unfixed
finding: it looks done, and it hides a decision the user never made. When in doubt, ask.

## 1. Load the review

- The user names a review file: use it.
- Otherwise: the newest file in `.code-reviews/` at the repository root
  (`git rev-parse --show-toplevel`; outside git, the working directory). Names start with
  `YYYY-MM-DD-HHMM`, so the newest sorts last.
- No review found: say so and suggest running `strict-review` first. Stop.

The saved file is the source of truth for numbering: "fix 4" means finding 4 in that file. If
the file ends with an `## Applied` section from an earlier run, read it: findings marked
`fixed` are done, and "fix the rest" means the ones still `open` or not yet attempted.

Name the review you're using in the first line of your reply.

## 2. Pick the findings

| User says | Findings |
|---|---|
| `fix all`, `apply the review`, no selection | every defect and convention; **ask** about the nits |
| `fix defects` / `fix conventions` | that section only, no question about the rest |
| `fix nits`, `fix all incl. nits`, `everything` | adds the nits, no question |
| `fix all except nits`, `no nits` | defects and conventions, no question |
| numbers (`fix 1, 4, 13`) | exactly those, nits included: naming one is asking for it |
| `fix the rest` | not yet `fixed`/`skipped` in the `## Applied` section; **ask** about nits not yet decided |

Nits are nice-to-have: don't apply them silently, and don't drop them silently either. When the
user's request covers the whole review but doesn't say whether nits are in, ask about them in
the question round of step 5, alongside any other questions. When they picked a section or
numbers, they already said what they want: don't ask about the rest.

"Outside this change" items aren't numbered findings: leave them unless the user names them.

## 3. Check each finding against the code as it is now

Read every file in scope in full. The code may have changed since the review:

- In git: compare the header's `base` with `git rev-parse --short HEAD`, and look at
  `git diff <base> -- <files>` plus uncommitted changes. Outside git, compare the code quoted in
  the finding with the file.
- Line numbers in the review are hints. Find each finding by the code it describes.
- The problem is gone (the user already fixed it): mark it `already fixed`, don't touch it.
- The code changed so much that you can't tell whether the finding still applies: ask.

## 4. Decide what needs the user

A finding is **clear** when the review's Fix line says what to do, the code holds everything
the fix needs, and any reasonable reading gives the same behaviour. Apply it.

It **needs the user** when any of these is true:

- The review hands them a decision: "you decide", "your call", "up to you", "depends on what
  your API expects", options listed without a winner, or "once you've decided".
- The fix needs facts that aren't in the code: an expected status code, a business rule, an
  environment variable name, whether a `data-testid` exists in the app, what seed data holds.
- The finding is conditional ("if it's meant as a journey", "unless order 1 is seed data") and
  the code doesn't tell you which case holds.
- Two fixes are reasonable and behave differently (raise vs. clamp, return `None` vs. raise).
- The fix changes a public interface whose callers you can't see (a package's exported API, a
  function other repos may import). Callers inside the repo: update them, no question needed.
- The fix adds a dependency (Faker, tenacity, a new pytest plugin).

A finding can be partly clear: apply the clear part and ask only about the rest (e.g. send the
auth header only when there's a token, but ask whether `Bearer ` belongs in it).

Matters of style the review already settled (the name it suggests, `HTTPStatus` vs. a number)
are not questions. Don't ask what the review answers.

## 5. Ask, once, before editing

Collect every question first and ask them together, before changing any file: an answer can
change other fixes (choosing `Decimal` changes the type hints too), and one round of questions
is easier on the user than interruptions between edits.

- Use the `AskUserQuestion` tool when it's available (up to 4 questions per call; make further
  calls for more). Otherwise ask in plain text as a numbered list and wait for the reply.
- Each question: the finding number and title, the decision in one sentence, and 2–4 concrete
  options taken from the review and the code. Mark the one the review recommends, if any. The
  user can always answer "skip".
- Don't ask about findings the user didn't pick.
- The nit question (when step 2 calls for it): list each nit by number and title and let the
  user choose all, none or some (with `AskUserQuestion`, a multi-select with one option per nit
  when there are at most 4; otherwise options "all", "none", "I'll list them"). The answer
  decides which nits are applied; "skip" or no answer means none.

Findings the user skips, or doesn't answer, stay `open`. If another picked finding depends on
one of them (tests for a rule that wasn't decided, a type that depends on the money decision),
do the independent part and say what's left.

## 6. Apply

- Do what the finding's Fix says, with the smallest change that achieves it. No drive-by
  refactors, no reformatting of untouched lines, no fixes for findings that weren't picked,
  even ones on the same line. Do clean up what your own fix leaves dead (an import it made
  unused), and say so. Two picked findings on the same code are edited together so the
  result is consistent (a rename plus type hints on one `def`).
- Follow the project's style and the Python version from `pyproject.toml`, as the review did.
- A finding that asks for tests: add them where the project keeps tests (or `tests/` / beside
  the module if there's no convention), cover the cases the finding names, and assert the
  **intended** behaviour, not whatever the code returns. Leave out cases whose expected result
  depends on an open decision, and say so.
- Renames: update every use in the repo (`grep` for the old name), including tests and docs.

## 7. Verify

Use the interpreter search from strict-review (`.venv`, then `uv run python`, `python3`,
`python`, `py`; `-B` so no `__pycache__` is left behind). Don't install anything without asking.

1. Check every changed file parses, without writing a `.pyc` (`py_compile` writes one even
   with `-B`):
   `python -B -c "import sys; [compile(open(f, encoding='utf-8').read(), f, 'exec') for f in sys.argv[1:]]" <files>`
2. If ruff is available and configured, `ruff check <changed files>`. Report only problems your
   change introduced.
3. pytest: the tests you added or touched, and the tests that import the changed modules.
   Tests that need a live server, a browser or credentials: run `pytest --collect-only` on them
   instead and say they weren't executed. Don't run them just because something answers on
   that port: it may be the user's dev or shared environment, and the tests create and delete
   data there. Run them only if the user says the environment is meant for it.
4. A test that fails because of your change: fix the change. A test that asserted the old,
   wrong behaviour is a decision (the user may rely on it): don't edit its expectation silently.
   Ask or report it.

## 8. Record and report

Append to the review file (don't rewrite the review above it):

```markdown
## Applied 2026-12-04T16:40:00+01:00
- 1 open: needs a decision (cap at 100 or raise ValueError)
- 2 fixed: Decimal with ROUND_HALF_UP
- 3 skipped: user chose to keep the current rule
- 5 already fixed
- 13 skipped: user left out the nits
- 7 fixed partly: tests added except over-100 % case (depends on 1)
```

Statuses: `fixed`, `fixed partly`, `already fixed`, `skipped` (with why, e.g. `user left out the nits`), `open`
(waiting on a decision), `failed` (with the error). A later run appends a new section.

Don't stage or commit. Then reply briefly:

```markdown
Applied <review file>: <x> fixed, <y> open, <z> skipped

- 2 · `pricing.py:17` money in Decimal, rounded half-up
- 4 · `pricing.py:12` rejects a single `str` as `codes`
- ...

Open: 1 (cap or raise?), 3 (which codes count?)
Nits left out: 13, 14 — reply `fix 13, 14` if you change your mind.
Tests: `pytest test_pricing.py` 6 passed. <or what couldn't run, and why>
```

One line per finding: number, where, what changed. The user reads the diff for the details.
