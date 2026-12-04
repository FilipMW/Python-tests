"""Shop e2e: opts in to the checkout fixtures. Importing a fixture into conftest.py makes it
available to every test in this folder (pytest finds fixtures by name, so the imports look unused).
"""
from qa.fixtures.checkout import basket_with_items, placed_order, product  # noqa: F401
