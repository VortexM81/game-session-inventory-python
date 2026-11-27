"""Session inventory service for a game storefront account area."""
from __future__ import annotations
import json, os, time, urllib.error, urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Mapping

class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Mapping[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, dict(detail), status

@dataclass(frozen=True)
class SessionView:
    session_id: str
    device_label: str
    last_seen: str
    current: bool = False

@dataclass(frozen=True)
class PlayerAsset:
    asset_id: str
    player_id: str
    kind: str
    title: str

@dataclass(frozen=True)
class LiveEvent:
    event_id: str
    player_id: str
    status: str
    title: str

@dataclass(frozen=True)
class ModerationQueueItem:
    queue_id: str
    asset_id: str
    reason: str
    state: str = "pending"

@dataclass(frozen=True)
class SignOutDecision:
    player_id: str
    kept_session_id: str
    revoked_session_ids: tuple[str, ...]

class InfraiAuth:
    # The copied capability idiom is auth.session.list_for_user.
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key, self.base_url = api_key, base_url.rstrip("/")

    def _request(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=payload,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    status, raw = response.status, response.read()
                envelope = json.loads(raw.decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
                return envelope
            except urllib.error.HTTPError as error:
                envelope = json.loads(error.read().decode("utf-8"))
                if not envelope.get("ok"):
                    detail = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                    if error.code == 429 and attempt < 2:
                        retry_after = int(error.headers.get("Retry-After", "1"))
                        time.sleep(max(retry_after, 2 ** attempt))
                        continue
                    raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, error.code)
                return envelope
            except (urllib.error.URLError, TimeoutError) as error:
                if attempt == 2:
                    raise RuntimeError("session service transport failed") from error
                time.sleep(2 ** attempt)
        raise RuntimeError("session service request exhausted")

    def list_sessions(self, user_id: str) -> list[SessionView]:
        envelope = self._request("GET", f"/v1/auth/session/list_for_user/{user_id}")
        data = envelope.get("data") or {}
        return [SessionView(row["session_id"], row.get("device_label", "device"), row.get("last_seen", ""))
                for row in data.get("items", [])]

    def revoke_session(self, session_id: str) -> None:
        self._request("POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id})

def sign_out_other_devices(auth: InfraiAuth, player_id: str, current_session_id: str) -> SignOutDecision:
    sessions = auth.list_sessions(player_id)
    other_ids = tuple(s.session_id for s in sessions if s.session_id != current_session_id)
    for session_id in other_ids:
        auth.revoke_session(session_id)
    return SignOutDecision(player_id, current_session_id, other_ids)

def demo_payload(decision: SignOutDecision) -> dict[str, Any]:
    return {"decision": asdict(decision), "message": "The current checkout stays signed in."}

def configured_auth() -> InfraiAuth:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set INFRAI_API_KEY before running the service.")
    return InfraiAuth(api_key)
