"""Profiles and following.

TODO:
  - unfollow: following goes back to false
  - following the same user twice gives 400; following yourself gives 400 (parametrize both)
  - following a user that doesn't exist gives 404
"""
import pytest

from qa.api import ConduitApi
from qa.assertions import expect_ok
from qa.builders.conduit import UserAccount
from qa.models.conduit import ProfileInResponse


@pytest.mark.jira("RW-601")
def test_get_profile_anonymously(api: ConduitApi, user: UserAccount) -> None:
    profile = expect_ok(api.get_profile(user.username), ProfileInResponse).profile

    assert profile.username == user.username
    assert profile.following is False  # nobody is logged in, so nobody follows


@pytest.mark.jira("RW-602")
def test_follow_shows_in_profile(other_api: ConduitApi, api: ConduitApi, user: UserAccount) -> None:
    assert expect_ok(other_api.follow(user.username), ProfileInResponse).profile.following is True

    # `following` is per viewer: true for the follower, still false for anyone else.
    assert expect_ok(other_api.get_profile(user.username), ProfileInResponse).profile.following is True
    assert expect_ok(api.get_profile(user.username), ProfileInResponse).profile.following is False
