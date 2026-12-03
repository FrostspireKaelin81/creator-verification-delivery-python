import json

from creator_verification import CreatorVerification, InfraiClient, resend_and_surface


class Reply:
    def __init__(self, payload):
        self.status = 200
        self.headers = {}
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_delivered_code_releases_ready_asset_and_notifies_subscriber():
    calls = []

    def opener(request):
        calls.append((request.method, request.full_url))
        return Reply({"ok": True, "data": {"events": [{"status": "delivered"}]}})

    result = resend_and_surface(
        InfraiClient("test-key", opener),
        CreatorVerification("sub_7", "msg_42", "asset_9"),
    )

    assert result.delivery_state == "delivered"
    assert result.content_state == "ready"
    assert result.notification == "subscriber sub_7: verification code delivered"
    assert calls == [
        ("POST", "https://api.infrai.cc/v1/sms/resend/msg_42"),
        ("GET", "https://api.infrai.cc/v1/sms/events/msg_42"),
    ]
