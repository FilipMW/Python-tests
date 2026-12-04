"""qa: a testing library for the RealWorld (Conduit) app: REST API and React UI.

Layers (each a subpackage):
  utils       settings from env/.env
  api         HTTP clients: base (transport + logging), conduit (one method per endpoint)
  models      Pydantic models generated from schemas/conduit.openapi.json (gitignored, run scripts/codegen.py)
  assertions  checks that turn responses into typed models or verify error responses
  builders    unique test data
  pages       Playwright page objects
  fixtures    pytest fixtures, loaded as a plugin (base) or opted into per folder (feature modules)
  reporting   pytest plugin linking tests to Jira keys
"""
