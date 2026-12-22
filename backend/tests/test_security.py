from datetime import UTC, datetime
from uuid import uuid4

import jwt
import pytest

from app.core.config import settings
from app.core.security import ALGORITHM, create_access_token, decode_access_token


def test_access_token_round_trip():
    user_id = uuid4()
    assert decode_access_token(create_access_token(user_id)) == user_id


def test_access_token_requires_expiration_claim():
    token = jwt.encode(
        {"sub": str(uuid4()), "type": "access", "iat": datetime.now(UTC)},
        settings.jwt_secret_key,
        algorithm=ALGORITHM,
    )
    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


def test_access_token_rejects_wrong_token_type():
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "type": "refresh",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC).timestamp() + 60,
        },
        settings.jwt_secret_key,
        algorithm=ALGORITHM,
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)
