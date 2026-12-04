---
skill: strict-review
created: 2026-12-04T16:19:39+01:00
scope: diff
base: __BASE__
files: [pricing.py]
findings: {defects: 7, conventions: 5, nits: 2}
---

**Review: uncommitted changes in `pricing.py` (new `applyDiscount`)** · 14 findings: 7 defects, 5 conventions, 2 nits
No `pyproject.toml` or lint config found, so I assumed Python 3.10+ and ruff/black defaults; the behaviour claims below were run on Python 3.13.

### Defects
1. `pricing.py:16-17` · **The discount can go past 100% and produce a negative price**
   `pct` is never bounded, and VIP adds 15 on top of whatever the caller passed, so `applyDiscount(100, pct=90, codes=["VIP"])` returns `-5.0`. A negative total at checkout is a refund the customer was never owed. You need to decide what should happen here: cap the total at 100 (`min(pct + 15, 100)`), or reject a `pct` outside 0–100 with `ValueError`. You also need to decide whether VIP should stack on a custom `pct` at all.
   Fix: once you've decided, validate `pct` before line 17.

2. `pricing.py:17-18` · **Money computed in `float` and rounded with `round()`**
   Floats can't represent most cent values exactly, and `round()` rounds halves to the nearest even digit. That gives `applyDiscount(2.25, codes=["X"])` → `2.02` (the exact value is 2.025, so half-up gives 2.03), `0.35` → `0.31`, and `4.45` → `4.0`. These off-by-a-cent results add up across orders and break any test that compares against a spreadsheet or the backend.
   Fix: take and return `Decimal`, and quantize with an explicit rounding mode.
   ```python
   from decimal import ROUND_HALF_UP, Decimal
   discounted = price * (1 - Decimal(pct) / 100)
   return discounted.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
   ```

3. `pricing.py:13-17` · **Any code at all earns the base discount**
   The only check is whether `codes` is empty, so `applyDiscount(100, codes=["TYPO"])` returns `90.0`: a typo or a made-up code gets 10% off. With no codes the default `pct=10` is ignored, which makes the default misleading. This is your business rule to settle. Either only known codes unlock a discount (check against a `KNOWN_CODES` set), or the base `pct` applies to everyone and codes only add extras.
   Fix: once you've decided, check the codes against an explicit set instead of `len(codes)`.

4. `pricing.py:15` · **A single string passes as `codes` and matches substrings**
   `"VIP" in codes` on a `str` is a substring test, so `applyDiscount(100, codes="NOTVIPX")` returns `75.0` (VIP applied). Passing `codes="SUMMER"` instead of `["SUMMER"]` is an easy slip, and nothing stops it.
   Fix: annotate `codes: Collection[str]` and reject strings at the top of the function.
   ```python
   if isinstance(codes, str):
       raise TypeError("codes must be a collection of codes, not a single str")
   ```

5. `pricing.py:11` · **Mutable default argument `codes=[]`**
   The list is created once when `def` runs and is shared by every call that omits `codes`. The function doesn't mutate it today, so nothing breaks yet. But the first `codes.append(...)` someone adds would leak codes into every later call made without codes.
   Fix: `codes: Collection[str] = ()`. An empty tuple is immutable, so the problem can't come back.

6. `pricing.py:14` · **The early return skips the rounding and changes the return type**
   With no codes you get `price` back untouched: `applyDiscount(100)` → `100` (an `int`), while `applyDiscount(100, codes=["X"])` → `90.0` (a `float`). Every other path is rounded to cents, so callers get a different type and precision depending on the branch.
   Fix: send every path through the same quantize step (finding 2), so the function always returns a `Decimal` with two decimal places.

7. `pricing.py:11-18` · **The new pricing rules have no tests**
   The repo has no tests, and this function has branches, a bonus rule and rounding. Findings 1–4 would each have been caught by a one-line case.
   Fix: add a parametrized `test_pricing.py` with these cases: no codes, an ordinary code, `"VIP"`, a total `pct` over 100, a half-cent result (`2.25` at 10%), and `codes` passed as a single string.

### Conventions
8. `pricing.py:11` · **camelCase function name**
   PEP 8 names functions in `snake_case`. `applyDiscount` also clashes with `calc` in the same module.
   Fix: `def apply_discount(...)`.

9. `pricing.py:11` · **No type hints**
   Without annotations, nothing tells a caller that `codes` must be a collection rather than a string (finding 4), or that the function returns money.
   Fix: `def apply_discount(price: Decimal, pct: int = 10, codes: Collection[str] = ()) -> Decimal:` with `from collections.abc import Collection`.

10. `pricing.py:11-12` · **No docstring, and the comment repeats the name**
    `# apply discount` says what the name already says. The things a reader needs to know aren't written down anywhere: what VIP adds, whether it stacks, and how the result is rounded.
    Fix: replace the comment with a docstring, e.g. `"""Return the price after the percentage discount; VIP adds 15 points."""`.

11. `pricing.py:15-16` · **Magic code and number**
    `"VIP"` and `15` are business rules buried in the logic. When the VIP bonus changes, someone has to find them by searching the code.
    Fix: module constants `VIP_CODE = "VIP"` and `VIP_BONUS_PCT = 15`.

12. `pricing.py:13` · **`len(codes) == 0` instead of a truthiness check**
    An empty collection is falsy in Python, and `if not codes:` is the idiomatic form (PEP 8). If you settle finding 3 with a known-codes check, this line goes away anyway.
    Fix: `if not codes:`.

### Nits
13. `pricing.py:16` · **Reassigning the parameter `pct`**
    After line 16, `pct` no longer means what the caller passed, which makes the arithmetic harder to follow and to debug.
    Fix: give the result its own name, e.g. `total_pct = pct + VIP_BONUS_PCT if VIP_CODE in codes else pct`.

14. `pricing.py:11` · **`pct` and `codes` can be passed positionally**
    `applyDiscount(100, 25, ["VIP"])` has two bare numbers next to each other, so a swapped price and percentage reads fine and passes silently.
    Fix: make them keyword-only: `def apply_discount(price, *, pct=10, codes=()):`.

### Outside this change
- `pricing.py:7-8` `calc` catches `Exception` and passes, so a bad input silently returns `None` instead of raising.
- `pricing.py:4` `calc(x, y)` has no type hints, no docstring and uninformative parameter names.

Reply `fix all`, `fix defects` or `fix 1, 4, 7` and I'll apply them.
