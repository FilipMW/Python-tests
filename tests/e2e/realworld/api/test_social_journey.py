"""E2E: following an author and the personal feed.

TODO(you), following test_author_journey.py. Two users from conduit_api_factory, A and B:
  1. A's feed is empty.
  2. A follows B: B's profile shows following=true for A, false for an anonymous client.
  3. B publishes two articles: both are in A's feed (check the order, and remember the
     oldest-first bug in tests/component/realworld/api/test_feed.py).
  4. A favourites one: ?favorited=<A> lists exactly that one.
  5. A unfollows B: A's feed is empty again, but the favourite stays.
"""
