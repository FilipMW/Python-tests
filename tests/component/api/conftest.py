"""Opts in to the article fixtures (article, comment). Importing a fixture into conftest.py makes it
available to every test in this folder (pytest finds fixtures by name, so the imports look unused).
"""
from qa.fixtures.articles import article, comment  # noqa: F401
