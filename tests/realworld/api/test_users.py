import pytest

from tests.realworld.support.conduit_client import ConduitClient
from tests.realworld.support.factories import UserData, new_user

pytestmark = pytest.mark.api  # applies the marker to every test in this module


@pytest.mark.smoke
def test_register_returns_token(api: ConduitClient) -> None:
    data = new_user()

    response = api.register(data)

    assert response.status_code == 201
    body = response.json()["user"]
    assert body["username"] == data.username
    assert body["email"] == data.email
    assert body["token"]


@pytest.mark.smoke
def test_login_with_valid_credentials(api: ConduitClient, user: UserData) -> None:
    response = api.login(user.email, user.password)

    assert response.status_code == 200
    assert response.json()["user"]["username"] == user.username


def test_register_duplicate_email_is_rejected(api: ConduitClient, user: UserData) -> None:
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
def test_login_with_bad_credentials_fails(api: ConduitClient, user: UserData, email: str | None, password: str) -> None:
    response = api.login(email or user.email, password)

    assert response.status_code == 400


def test_current_user_requires_auth(api: ConduitClient) -> None:
    assert api.current_user().status_code == 403


def test_current_user_with_token(auth_api: ConduitClient, user: UserData) -> None:
    response = auth_api.current_user()

    assert response.status_code == 200
    assert response.json()["user"]["email"] == user.email


@pytest.mark.xfail(
    strict=True,
    reason="BUG: spec says {'errors': {'body': [...]}}, backend returns {'errors': [...]}. "
    "This is the root cause of the blank login page (see tests/realworld/ui/test_known_bugs.py).",
)
def test_login_error_body_follows_spec(api: ConduitClient, user: UserData) -> None:
    body = api.login(user.email, "wrong").json()

    assert isinstance(body["errors"], dict)
    assert all(isinstance(messages, list) for messages in body["errors"].values())
