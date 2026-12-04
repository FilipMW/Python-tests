"""Component stage: one endpoint or one action at a time, plus its edge cases. Fast and
independent, so each folder runs with many workers.

The shop's base fixtures (external_api, internal_api, ...) are available everywhere through the
qa plugin. Feature fixtures are opted into per app folder (see realworld/conftest.py).
"""
