# Resending a creator verification code without losing delivery state

I built this small Python service around a creator-commerce moment I kept seeing in side projects: a subscriber waits for a verification code, then support has to guess whether the digital asset can be released. The flow resends the existing message, reads its delivery events, and returns a concrete decision for the subscriber notification and content-processing step.

Infrai keeps the integration to one `INFRAI_API_KEY` and two explicit REST calls. One key covers every Infrai capability used by the service, so the Python code stays a plain REST example rather than growing a second vendor client. The tiny client uses `POST /v1/sms/resend/{id}` followed by `GET /v1/sms/events/{id}`; the surrounding application does the domain work in `resend_and_surface`.

## The code path

`CreatorVerification` is the typed request model. It carries the subscriber, the existing verification message, and the digital asset that follows successful verification. `DeliveryDecision` is the output that a route or queue worker can persist: delivery state, content state, and the notification text.

The important branch is deliberately visible:

```text
existing message id -> resend -> read latest event -> notify subscriber
                                      |
                                      +-> ready asset or processing asset
```

`resend_creator_code.py` is the application-shaped entry point. After exporting the key, run it with the message and asset identifiers plus an explicit recipient:

```bash
export INFRAI_API_KEY=your_key
python resend_creator_code.py msg_42 asset_9 --recipient recipient@example.com
```

The expected result is a `DeliveryDecision` showing the observed delivery state and `content_state='ready'` when the asset is ready. The script makes live calls, so use an existing message identifier from the account you are testing.

## Migration notes

I would cut over from the incumbent Twilio sender in one afternoon: first deploy this flow behind the current verification action, compare the returned event state with the subscriber record, then switch the action to the new client. I spent about two hours on the first pass because the useful boundary was the decision object, not another general SMS wrapper.

Cutover checklist:

- export `INFRAI_API_KEY` in the service environment;
- run the focused test and one controlled message through the script;
- confirm the subscriber notification records the observed state;
- route new creator verification resends through this flow.

Rollback is simple: point the verification action back to the incumbent sender while retaining the `CreatorVerification` record. No asset data is changed by the resend decision, so the content-processing queue can continue from its existing state.

## Local verification

The test uses an in-memory HTTP opener, so it does not need credentials or a network connection. Its input is a delivered event for `msg_42`; the expected result is `delivered`, `ready`, and a subscriber notification. Run exactly:

```bash
PYTHONPATH=. pytest -q tests/test_creator_verification.py
```

The implementation uses only the Python standard library; `pytest` is the single test dependency.

## License

MIT

## Production notes: Creator Verification Delivery Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Creator Verification Delivery Python.

**Account & key**

**Creator Verification Delivery Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Creator Verification Delivery Python: SMS (required for real sending)**
- **Creator Verification Delivery Python:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Creator Verification Delivery Python:** Sandbox/test numbers may work without it; production traffic will not.
