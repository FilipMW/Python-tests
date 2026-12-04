"""Customer data: addresses, and (your exercise) a builder for the registration process."""
from faker import Faker

from qa.models.external import Address

fake = Faker()


def address(**overrides: str) -> Address:
    """A valid shipping address. Override single fields: address(country="DE")."""
    values = {
        "name": fake.name(),
        "street": fake.street_address(),
        "city": fake.city(),
        "postcode": fake.postcode(),
        "country": "PL",
    } | overrides
    return Address(**values)


# TODO(you): CustomerBuilder, following ProductBuilder in catalogue.py.
#   CustomerBuilder().with_email(...).with_password(...).register(external_api) -> Customer
#   It needs: POST /customers (ExternalApi.register_customer exists already) with a unique email,
#   and should remember the password, so a test can then call external_api.log_in(email, password).
