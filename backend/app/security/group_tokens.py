"""Scoped group access tokens for PRITHVI LAB.

A group access token authorises exactly one group workspace inside one
investigation session. It carries no personal data, is signed with an
HMAC-SHA256 server secret, expires, and is bound to the session's
``access_epoch`` so revocation is a single integer bump.

Format: ``grp.<base64url(payload-json)>.<base64url(signature)>``
"""

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

TOKEN_PREFIX = "grp."

TOKEN_VERSION = 1
TOKEN_TYPE_GROUP = "group"
TOKEN_TYPE_SHARED_DEVICE = "shared_device"

# Group workspaces are scoped to the school day; tokens are
# intentionally short-lived.
GROUP_TOKEN_TTL_SECONDS = 12 * 3600
SHARED_DEVICE_TOKEN_TTL_SECONDS = 8 * 3600


class GroupTokenError(ValueError):
    """Raised when a group access token cannot be verified."""


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    try:
        return base64.urlsafe_b64decode(value + padding)
    except Exception as exc:
        raise GroupTokenError("Malformed token encoding.") from exc


def _sign(payload_b64: str, secret: str) -> str:
    digest = hmac.new(
        secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _b64url_encode(digest)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def mint_group_token(
    *,
    token_type: str,
    session_id: UUID,
    group_id: UUID,
    runner_actor_id: UUID,
    access_epoch: int,
    secret: str,
    ttl_seconds: int,
    now: datetime | None = None,
) -> str:
    """Issue a signed scoped token for one group workspace."""
    if not secret.strip():
        raise ValueError("A server-side token secret is required.")

    if token_type not in {TOKEN_TYPE_GROUP, TOKEN_TYPE_SHARED_DEVICE}:
        raise ValueError("token_type is not supported.")

    issued = now or _now()
    payload = {
        "v": TOKEN_VERSION,
        "typ": token_type,
        "sid": str(session_id),
        "gid": str(group_id),
        "rid": str(runner_actor_id),
        "epoch": int(access_epoch),
        "iat": int(issued.timestamp()),
        "exp": int(issued.timestamp()) + int(ttl_seconds),
        "jti": secrets.token_hex(8),
    }
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signature = _sign(payload_b64, secret)
    return f"{TOKEN_PREFIX}{payload_b64}.{signature}"


@dataclass(frozen=True, slots=True)
class GroupTokenPayload:
    """A verified group token payload."""

    token_type: str
    session_id: UUID
    group_id: UUID
    runner_actor_id: UUID
    access_epoch: int
    issued_at: datetime
    expires_at: datetime


def decode_group_token(
    token: object,
    *,
    secret: str,
    now: datetime | None = None,
) -> GroupTokenPayload:
    """Verify signature, version and expiry; return the payload."""
    if not isinstance(token, str) or not token.startswith(TOKEN_PREFIX):
        raise GroupTokenError("Not a group access token.")

    if not secret.strip():
        raise GroupTokenError("Token verification is not configured.")

    body = token[len(TOKEN_PREFIX):]
    try:
        payload_b64, signature = body.rsplit(".", 1)
    except ValueError as exc:
        raise GroupTokenError("Malformed token.") from exc

    expected = _sign(payload_b64, secret)
    if not hmac.compare_digest(expected, signature):
        raise GroupTokenError("Invalid token signature.")

    try:
        payload = json.loads(_b64url_decode(payload_b64))
    except (GroupTokenError, json.JSONDecodeError) as exc:
        raise GroupTokenError("Malformed token payload.") from exc

    if not isinstance(payload, dict) or payload.get("v") != TOKEN_VERSION:
        raise GroupTokenError("Unsupported token version.")

    current = now or _now()
    expires_epoch = payload.get("exp")
    issued_epoch = payload.get("iat")
    if not isinstance(expires_epoch, int) or not isinstance(issued_epoch, int):
        raise GroupTokenError("Malformed token timestamps.")

    if current.timestamp() >= expires_epoch:
        raise GroupTokenError("This group access token has expired.")

    try:
        session_id = UUID(str(payload["sid"]))
        group_id = UUID(str(payload["gid"]))
        runner_actor_id = UUID(str(payload["rid"]))
        epoch = int(payload["epoch"])
        token_type = str(payload["typ"])
    except (KeyError, ValueError, TypeError) as exc:
        raise GroupTokenError("Malformed token claims.") from exc

    if token_type not in {TOKEN_TYPE_GROUP, TOKEN_TYPE_SHARED_DEVICE}:
        raise GroupTokenError("Unsupported token type.")

    return GroupTokenPayload(
        token_type=token_type,
        session_id=session_id,
        group_id=group_id,
        runner_actor_id=runner_actor_id,
        access_epoch=epoch,
        issued_at=datetime.fromtimestamp(issued_epoch, tz=timezone.utc),
        expires_at=datetime.fromtimestamp(expires_epoch, tz=timezone.utc),
    )
