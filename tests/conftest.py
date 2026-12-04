"""Root conftest. The first folder level is the CI stage, the second the app under test:

  tests/component/   one endpoint or one action at a time, plus edge cases   (Jenkins stage "Component")
      shop/            the shop's external + internal APIs
      realworld/api/   RealWorld REST API
      realworld/ui/    RealWorld UI (Playwright)
  tests/e2e/         whole user paths, many steps chained                     (Jenkins stage "E2E")
      shop/, realworld/api/, realworld/ui/

Every leaf folder runs as its own pytest process (`pytest tests/e2e/shop -n 2`), so its workers
never pick up another folder's tests. The library's base fixtures and Jira marker come from the
qa package plugin; feature fixtures are opted into by each folder's conftest.py.
"""
import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Marks tests by folder: everything under an `api/` folder gets `api`, under `ui/` gets `ui`.
    So `pytest -m "not ui"` skips the browser tests in any stage."""
    for item in items:
        parts = item.path.relative_to(item.config.rootpath).parts
        if "ui" in parts:
            item.add_marker(pytest.mark.ui)
        elif "api" in parts:
            item.add_marker(pytest.mark.api)
