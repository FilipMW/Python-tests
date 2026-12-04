"""qa: a testing library for the shop's two REST APIs.

Layers (each a subpackage):
  utils       settings from env/.env
  api         HTTP clients: base (transport + session token), external (/store), internal (/admin)
  models      Pydantic models generated from schemas/*.openapi.json (gitignored, run scripts/codegen.py)
  assertions  checks that turn responses into typed models or verify error responses
  builders    test data builders per business area
  fixtures    pytest fixtures, loaded as a plugin (base) or per test stage (feature modules)
  reporting   pytest plugin linking tests to Jira keys
"""
