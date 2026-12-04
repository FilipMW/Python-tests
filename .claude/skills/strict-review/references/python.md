# Python checklist

Go through every section for every file in scope. Each item says what to look for and the
better form. Respect the project's Python version and configured tools (see SKILL.md step 1).

## Contents

1. Naming
2. Type hints
3. Modern idioms
4. Docstrings and comments
5. Imports and module layout
6. Errors and exceptions
7. Function and class design
8. Values, constants and comparisons
9. Logging and output
10. Resources
11. Libraries: pydantic v2, httpx
12. Formatting

## 1. Naming (PEP 8)

- `snake_case` functions, variables, modules; `PascalCase` classes; `UPPER_SNAKE` module-level
  constants; `_leading_underscore` for module/class internals. camelCase is the most common
  TS carry-over.
- Shadowed builtins: `id`, `type`, `list`, `dict`, `input`, `filter`, `format`, `hash`, `min`,
  `max`, `sum`, `all`, `any`, `next`, `iter`, `object`, `vars`, `dir`, `open`, `file`, `str`.
  Rename (`user_id`, `kind`, `items`) — shadowing breaks later use of the builtin in that scope.
- Booleans read as yes/no questions: `is_active`, `has_items`, `should_retry`.
- No abbreviations a reader must decode (`resp` and `ctx` are fine by convention; `usr_lst`,
  `cfg2`, `tmp_d` are not). No single letters outside comprehensions, short lambdas, `i`/`j`
  indices and math.
- Names say what, not the type: `users` not `user_list`; `by_id` not `user_dict`.
- Functions are verbs (`create_user`), predicates are questions (`is_expired`).
- Exception classes end in `Error`.

## 2. Type hints (PEP 484/585/604)

- Every function and method signature has parameter and return annotations, including
  `-> None`. Fixtures and tests too (`def test_x(client: ApiClient) -> None`).
- Modern spelling (3.10+): `X | None` not `Optional[X]`, `A | B` not `Union[A, B]`,
  `list[str]`/`dict[str, int]` not `typing.List`/`Dict` (3.9+). `collections.abc` for
  `Callable`, `Iterable`, `Iterator`, `Mapping`, `Sequence`.
- Parameters accept the loosest useful type (`Iterable[str]`, `Mapping`), returns give the most
  precise one (`list[str]`).
- `Any` only when truly unknowable. Prefer a `TypedDict`, dataclass, pydantic model or
  `Protocol` over `dict[str, Any]` for structured data.
- `Self` (3.11+) for fluent builders/`__enter__` returning self.
- `type Alias = ...` (3.12+) or `TypeAlias` for non-trivial aliases.
- `Literal["a", "b"]` or `StrEnum` (3.11+) instead of free strings with a fixed set of values.
- Generators: `Iterator[T]` / `Generator[T, None, None]` (yield fixtures included).
- `from __future__ import annotations` is unnecessary noise on 3.13 unless needed for forward refs.

## 3. Modern idioms

- f-strings instead of `%` or `.format()` (except in logging calls, see §9).
- `pathlib.Path` instead of `os.path` string juggling; `Path.read_text()` for small files.
- `enumerate(xs)` instead of `range(len(xs))`; `zip(a, b, strict=True)` when lengths must match.
- Comprehensions instead of `for` + `append`, when they stay readable (one `for`, one `if`).
  Not for side effects.
- `dict.get(k, default)`, `setdefault`, `collections.defaultdict`/`Counter` instead of manual
  key checks.
- `a | b` to merge dicts (3.9+); `str.removeprefix/removesuffix` instead of slicing.
- Unpacking: `first, *rest = xs`; `for key, value in d.items()`.
- `any()`/`all()` with generator instead of flag loops.
- `match` statements only when they read better than `if/elif` (structural shapes), not as a
  `switch` for two cases.
- `dataclasses.dataclass(frozen=True, slots=True)` or `NamedTuple` for plain records instead of
  bare dicts/tuples.
- `functools.cache`/`cached_property` instead of hand-rolled memo dicts.
- Walrus `:=` only where it removes a duplicated call, not to be clever.
- Ternary only for simple values; no nested ternaries.

## 4. Docstrings and comments (PEP 257)

- Public modules, classes and functions have a docstring; `"""triple double quotes"""`.
- First line: one sentence summary, imperative mood for functions ("Return…", not
  "Returns…" / "This function returns…"), ends with a period.
- Docstrings say what and why, not a restatement of the signature. Don't repeat types already
  in the annotations.
- Comments explain *why*; a comment that restates the code ("# increment i") should go.
- Stale comments that no longer match the code are a defect-level nit: they mislead.
- Commented-out code: delete it (git keeps history).
- `TODO` without context or ticket: say what and why, or remove.

## 5. Imports and module layout

- Order: stdlib, third-party, local — one blank line between groups, alphabetical within
  (isort/ruff `I`). One import per line for `import x`.
- No `from x import *`. No unused imports. Absolute imports preferred over relative.
- No imports inside functions unless avoiding a cycle or a heavy optional dependency — say which.
- Module constants at the top after imports; no executable side effects at import time
  (network calls, file writes) outside `if __name__ == "__main__":`.

## 6. Errors and exceptions

- Bare `except:` → defect (catches `KeyboardInterrupt`/`SystemExit`).
- `except Exception:` that swallows (`pass`, `return None`, log-and-continue) → defect unless
  justified by a comment. Catch the narrowest exception.
- Re-raise with context: `raise NewError(...) from err`; bare `raise` to re-raise as is.
- Keep the `try` block minimal — only the line that can raise.
- `else:` on `try` for code that should run only on success.
- Don't use exceptions for ordinary control flow where a check is clearer, but do prefer EAFP
  (`try: d[k]`) over racy check-then-act on files.
- Custom exceptions subclass a specific base (`ValueError`, project base error), not `Exception`
  directly, when the meaning fits.
- `assert` in library (non-test) code is not validation: it vanishes under `python -O`. Raise.

## 7. Function and class design

- Mutable default arguments (`def f(x=[])`, `={}`, `=set()`) → defect: shared across calls.
  Use `None` and create inside, or `field(default_factory=list)` in dataclasses.
- Boolean flag parameters that switch behaviour (`def get(user, admin=False)`) → make them
  keyword-only (`*, admin: bool = False`) or split the function.
- More than ~3 parameters, or several of the same type → keyword-only with `*`.
- Functions doing several things / longer than a screen / nested more than ~3 levels → split;
  prefer guard clauses and early returns over deep `if` nesting.
- `return` consistency: either every path returns a value or none does.
- Classes with only `__init__` and one method → a function. Classes holding only data → a
  dataclass. Getters/setters → plain attributes or `@property`.
- `@staticmethod` that doesn't belong to the class → module function.
- Global mutable state → pass it in or encapsulate.
- Dead code: unreachable branches, unused variables/parameters/functions.

## 8. Values, constants and comparisons

- `is None` / `is not None`, never `== None`. Never `is` with literals (`x is 1`, `s is "a"`).
- `if flag:` not `if flag == True:`; `if not items:` not `if len(items) == 0:` — but beware
  when `0`, `""` or `[]` is a valid value distinct from `None`: then `is None` is correct.
  (TS note: `[]` and `{}` are truthy in JS but **falsy** in Python.)
- `isinstance(x, T)` not `type(x) == T`.
- Magic numbers and strings → named constants or enums. HTTP status codes →
  `http.HTTPStatus.OK` (or the library's constant).
- Money/decimal quantities: `decimal.Decimal`, not `float`.
- Time: timezone-aware `datetime.now(UTC)` (3.11+ `datetime.UTC`); `datetime.utcnow()` is
  deprecated.
- `in` against a set/tuple literal for membership: `if status in {"a", "b"}:`.
- A parameter meant to be a collection of strings also accepts a single `str`, and `in` / `for`
  then work on characters: `"VIP" in "NOTVIPX"` is `True`. Type it `Collection[str]` and, for a
  public entry point, reject `str` explicitly.
- String building in a loop → `"".join(...)`.

## 9. Logging and output

- `print()` in library or test-support code → `logging`. Module logger:
  `logger = logging.getLogger(__name__)`.
- Logging calls use lazy `%s` formatting: `logger.info("Created %s", user_id)`, not f-strings
  (the string is built even when the level is off, and log aggregators group by template).
- `logger.exception(...)` inside `except` to keep the traceback; not `logger.error(str(e))`.
- Don't log secrets, tokens, full card numbers or passwords.

## 10. Resources

- Files, clients, sessions, locks: `with` blocks (or a fixture with `yield` + teardown).
  `httpx.Client()` created without `with`/`.close()` leaks connections.
- `open()` with explicit `encoding="utf-8"` for text (matters on Windows).
- `subprocess.run([...], check=True)` with a list, not `shell=True` with a string.

## 11. Libraries

### pydantic v2

- `model_dump()`/`model_dump_json()`/`model_validate()`/`model_copy()`; the v1 `.dict()`,
  `.json()`, `.parse_obj()`, `.copy()` are deprecated.
- `Field(default_factory=list)` for mutable defaults; `ConfigDict` not inner `class Config`.
- `@field_validator`/`@model_validator`, not v1 `@validator`.

### httpx

- Reuse one `Client` (base_url, timeout, headers) instead of module-level `httpx.get` per call.
- Set an explicit `timeout`; `response.raise_for_status()` where non-2xx is unexpected.
- Pass `params=`/`json=` instead of building query strings or `json.dumps` by hand.

## 12. Formatting

- Follow the configured formatter (ruff/black); with none configured, assume ruff/black
  defaults: 88-char lines, double quotes, trailing commas in multi-line literals.
- Two blank lines between top-level definitions, one between methods.
- No trailing whitespace; file ends with one newline.
- Formatting findings are nits; group them into one finding per file.
