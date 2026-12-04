"""Profiles and following.

TODO(you):
  - unfollow: following goes back to false
  - following the same user twice gives 400; following yourself gives 400 (parametrize both)
  - following a user that doesn't exist gives 404
"""
from qa.api import ConduitApi
from qa.builders.conduit import UserData


def test_get_profile_anonymously(api: ConduitApi, user: UserData) -> None:
    response = api.get_profile(user.username)

    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["username"] == user.username
    assert profile["following"] is False  # nobody is logged in, so nobody follows


def test_follow_shows_in_profile(other_api: ConduitApi, api: ConduitApi, user: UserData) -> None:
    assert other_api.follow(user.username).json()["profile"]["following"] is True

    # `following` is per viewer: true for the follower, still false for anyone else.
    assert other_api.get_profile(user.username).json()["profile"]["following"] is True
    assert api.get_profile(user.username).json()["profile"]["following"] is False
