"""E2E stage: whole user paths, each step building on the one before, across many endpoints
(and for the shop, across both APIs). Fewer workers than component: the tests are longer and
create more data.
"""
