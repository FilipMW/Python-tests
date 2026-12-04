"""Root conftest. Each folder below is one CI stage with its own conftest.py:

  tests/component/   one endpoint at a time, many workers         (Jenkins stage "Component")
  tests/e2e/         multi-step flows across both shop APIs        (Jenkins stage "E2E")
  tests/realworld/   API + UI examples against the RealWorld app   (Jenkins stage "RealWorld")

A stage runs as its own pytest process (`pytest tests/e2e -n 2`), so its workers never pick up
another stage's tests. The library's base fixtures and Jira marker come from the qa package plugin.

Command-line options must be registered here (or in a plugin): pytest reads options before it
loads the conftest files of subfolders.
"""
import os

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--api-url",
        default=os.getenv("API_URL", "http://localhost:8000/api"),
        help="RealWorld API root (env: API_URL)",
    )
