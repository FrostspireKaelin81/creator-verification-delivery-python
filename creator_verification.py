"""Creator verification resend flow with a small, typed Infrai client."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping


class InfraiError(RuntimeError):
    """An envelope-level response the caller should surface."""

    def __init__(self, error: Any, status: int) -> None:
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, opener: Any = urllib.request.urlopen) -> None:
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def _request(self, method: str, path: str) -> Mapping[str, Any]:
        request = urllib.request.Request(
            "https://api.infrai.cc" + path,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Accept": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt == 2:
                    raise RuntimeError(f"transport request failed: {exc}") from exc
                time.sleep(2**attempt)
                continue

            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error"), status)
            if status == 429:
                if attempt == 2:
                    raise RuntimeError("request was rate limited")
                retry_after = response.headers.get("Retry-After", "")
                delay = float(retry_after) if retry_after.isdigit() else 2**attempt
                time.sleep(delay)
                continue
            if status >= 500:
                raise RuntimeError(f"service request failed with HTTP {status}")
            return envelope
        raise RuntimeError("request retry budget exhausted")

    class _Sms:
        def __init__(self, client: "InfraiClient") -> None:
            self.client = client

        def resend(self, message_id: str) -> Mapping[str, Any]:
            # The copyable call shape is infrai.sms.resend(message_id).
            return self.client._request("POST", f"/v1/sms/resend/{message_id}")

        def events(self, message_id: str) -> Mapping[str, Any]:
            return self.client._request("GET", f"/v1/sms/events/{message_id}")

    @property
    def sms(self) -> "InfraiClient._Sms":
        return self._Sms(self)


@dataclass(frozen=True)
class CreatorVerification:
    subscriber_id: str
    message_id: str
    asset_id: str
    content_ready: bool = True


@dataclass(frozen=True)
class DeliveryDecision:
    subscriber_id: str
    asset_id: str
    delivery_state: str
    content_state: str
    notification: str


def resend_and_surface(client: InfraiClient, request: CreatorVerification) -> DeliveryDecision:
    """Resend the existing code, inspect its events, and release the next step."""
    client.sms.resend(request.message_id)
    event_reply = client.sms.events(request.message_id)
    events = event_reply.get("data", {}).get("events", [])
    state = events[-1].get("status", "pending") if events else "pending"
    content_state = "ready" if request.content_ready else "processing"
    notification = f"subscriber {request.subscriber_id}: verification code {state}"
    return DeliveryDecision(request.subscriber_id, request.asset_id, state, content_state, notification)
