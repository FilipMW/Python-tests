"""Users and authentication: register, log in, current user, update.

TODO(you):
  - a duplicate username is rejected (400), like the duplicate email below
  - registering without email or password gives 422; parametrize over the missing field
  - the spec says a request without a token gets 401, this backend gives 403.
    Record it as a strict xfail, like test_login_error_body_follows_spec.
"""
import pytest

from qa.api import ConduitApi
from qa.builders.conduit import UserData, new_user


@pytest.mark.smoke
def test_register_returns_token(api: ConduitApi) -> None:
    data = new_user()

    response = api.register(data)

    assert response.status_code == 201
    body = response.json()["user"]
    assert body["username"] == data.username
    assert body["email"] == data.email
    assert body["token"]


@pytest.mark.smoke
def test_login_with_valid_credentials(api: ConduitApi, user: UserData) -> None:
    response = api.login(user.email, user.password)

    assert response.status_code == 200
    assert response.json()["user"]["username"] == user.username


def test_register_duplicate_email_is_rejected(api: ConduitApi, user: UserData) -> None:
    duplicate = new_user()
    duplicate.email = user.email

    response = api.register(duplicate)

    assert response.status_code == 400


# parametrize: one test function, several cases. Each case shows up as its own test in the report.
@pytest.mark.parametrize(
    ("email", "password"),
    [
        pytest.param("nobody@example.com", "Passw0rd!", id="unknown-email"),
        pytest.param(None, "wrong-password", id="wrong-password"),
    ],
)
def test_login_with_bad_credentials_fails(api: ConduitApi, user: UserData, email: str | None, password: str) -> None:
    response = api.login(email or user.email, password)

    assert response.status_code == 400


def test_current_user_requires_auth(api: ConduitApi) -> None:
    assert api.current_user().status_code == 403


def test_current_user_with_token(auth_api: ConduitApi, user: UserData) -> None:
    response = auth_api.current_user()

    assert response.status_code == 200
    assert response.json()["user"]["email"] == user.email


def test_update_changes_only_given_fields(auth_api: ConduitApi, user: UserData) -> None:
    response = auth_api.update_user(bio="I test things")

    assert response.status_code == 200
    updated = response.json()["user"]
    assert updated["bio"] == "I test things"
    assert (updated["username"], updated["email"]) == (user.username, user.email)
    assert auth_api.current_user().json()["user"]["bio"] == "I test things"  # stored, not just echoed


@pytest.mark.xfail(
    strict=True,
    reason="BUG: spec says {'errors': {'body': [...]}}, backend returns {'errors': [...]}. "
    "This is the root cause of the blank login page (see tests/component/realworld/ui/test_login.py).",
)
def test_login_error_body_follows_spec(api: ConduitApi, user: UserData) -> None:
    body = api.login(user.email, "wrong").json()

    assert isinstance(body["errors"], dict)
    assert all(isinstance(messages, list) for messages in body["errors"].values())
