"""Microsoft OAuth2 device-code authentication for Outlook.com IMAP.

The app registration belongs to the user/maintainer. No client secret, password,
or borrowed client identifier is needed. Never log response bodies or tokens.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

BASE = "https://login.microsoftonline.com/consumers/oauth2/v2.0/"
SCOPE = "https://outlook.office.com/IMAP.AccessAsUser.All offline_access"
IMAP_HOST = "outlook.office365.com"
LOGIN_URL = "https://microsoft.com/devicelogin"
CLIENT_ID = "oauth_client_id"
REFRESH_TOKEN = "oauth_refresh_token"
GENERATION = "oauth_generation"


class OAuthError(Exception):
    """Only safe, local error codes; never provider text."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _post(endpoint: str, values: dict[str, str]) -> dict:
    if endpoint not in ("devicecode", "token"):
        raise ValueError("Invalid OAuth endpoint")
    req = Request(BASE + endpoint, data=urlencode(values).encode(),
                  headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
    try:
        try:
            with build_opener(_NoRedirect()).open(req, timeout=20) as response:
                data = json.loads(response.read(256_000))
        except HTTPError as err:
            with err:
                if err.code >= 500 or err.code == 429:
                    raise OAuthError("oauth_connection") from None
                data = json.loads(err.read(256_000))
    except (URLError, OSError, ValueError):
        raise OAuthError("oauth_connection") from None
    if not isinstance(data, dict):
        raise OAuthError("oauth_connection")
    if error := data.get("error"):
        known = {
            "authorization_pending": "oauth_pending", "slow_down": "oauth_slow_down",
            "authorization_declined": "oauth_declined", "access_denied": "oauth_declined",
            "expired_token": "oauth_expired", "invalid_grant": "oauth_reauth",
            "invalid_client": "oauth_client", "unauthorized_client": "oauth_client",
            "invalid_scope": "oauth_client", "bad_verification_code": "oauth_expired",
        }
        raise OAuthError(known.get(error, "oauth_failed"))
    return data


@dataclass
class DeviceCode:
    client_id: str
    device_code: str = field(repr=False)
    user_code: str = field(repr=False)
    expires_at: float
    interval: int
    next_poll: float


@dataclass(frozen=True)
class Tokens:
    access: str = field(repr=False)
    refresh: str = field(repr=False)


def _tokens(data: dict, previous: str = "") -> Tokens:
    access, refresh = data.get("access_token"), data.get("refresh_token") or previous
    if not isinstance(access, str) or not access or not isinstance(refresh, str) or not refresh:
        raise OAuthError("oauth_failed")
    return Tokens(access, refresh)


def start(client_id: str) -> DeviceCode:
    try:
        client_id = str(UUID(client_id.strip()))
    except (ValueError, AttributeError):
        raise OAuthError("oauth_client") from None
    data = _post("devicecode", {"client_id": client_id, "scope": SCOPE})
    now = time.monotonic()
    try:
        interval = max(5, int(data.get("interval", 5)))
        if not isinstance(data["device_code"], str) or not isinstance(data["user_code"], str):
            raise ValueError
        return DeviceCode(client_id, data["device_code"], data["user_code"], now + int(data["expires_in"]),
                          interval, now + interval)
    except (ValueError, KeyError, TypeError):
        raise OAuthError("oauth_failed") from None


def poll(code: DeviceCode) -> Tokens:
    now = time.monotonic()
    if now >= code.expires_at:
        raise OAuthError("oauth_expired")
    if now < code.next_poll:
        raise OAuthError("oauth_pending")
    code.next_poll = now + code.interval
    try:
        return _tokens(_post("token", {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "client_id": code.client_id, "device_code": code.device_code,
        }))
    except OAuthError as err:
        if str(err) == "oauth_slow_down":
            code.interval += 5
            code.next_poll = now + code.interval
        raise


def refresh(client_id: str, refresh_token: str) -> Tokens:
    return _tokens(_post("token", {"grant_type": "refresh_token", "client_id": client_id,
                                  "refresh_token": refresh_token, "scope": SCOPE}), refresh_token)


def xoauth2(user: str, token: str):
    """imaplib base64-encodes the initial response; subsequent challenge gets empty."""
    if any(c in user or c in token for c in ("\x00", "\x01", "\r", "\n")):
        raise ValueError("Invalid XOAUTH2 fields")
    first = True

    def respond(_challenge: bytes) -> bytes:
        nonlocal first
        if not first:
            return b""
        first = False
        return f"user={user}\x01auth=Bearer {token}\x01\x01".encode()
    return respond
