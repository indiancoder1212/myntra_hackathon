from sqlalchemy.orm import configure_mappers

from app.db.base import Base
from app.models import Address, AuthSession, User, UserProfile


def test_identity_models_register_with_metadata() -> None:
    configure_mappers()

    assert {"users", "user_profiles", "auth_sessions", "addresses"} <= set(Base.metadata.tables)
    assert User.__tablename__ == "users"
    assert UserProfile.__tablename__ == "user_profiles"
    assert AuthSession.__tablename__ == "auth_sessions"
    assert Address.__tablename__ == "addresses"


def test_user_has_expected_account_relationships() -> None:
    configure_mappers()

    assert User.profile.property.uselist is False
    assert User.sessions.property.uselist is True
    assert User.addresses.property.uselist is True
