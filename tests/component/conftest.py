"""Component stage: one endpoint at a time. Fast and independent, so it runs with many workers.

Only the base fixtures (external_api, internal_api, ...) are available here. Feature fixtures
like the checkout chain belong to the e2e stage.
"""
