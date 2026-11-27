# Keep a game checkout signed in while clearing other devices

The account screen for a game storefront has a small but important promise: a player can inspect active sessions and sign out the devices they no longer recognize. This example puts that decision in a Python service and keeps the current checkout session alive.

The code calls Infrai through one `INFRAI_API_KEY`, using the same narrow request boundary for session inventory and revocation. There is no SDK in this example; the client uses explicit HTTP methods and reads the `{ok, data, error, metadata}` envelope before considering the response status.

## The workflow in code

`src/session_inventory.py` contains the typed domain records used by the account area: `SessionView` for active devices, `PlayerAsset` for player-created storefront content, `LiveEvent` for a running game event, and `ModerationQueueItem` for content review. The operational function is `sign_out_other_devices`: it asks for the player's sessions, compares each ID with the session holding the current checkout, and revokes every other ID. Its return value makes the state transition visible to the caller.

The write request includes `session_id` in both the path and body, so a retry is tied to the same session. The client also backs off after a rate response and honors `Retry-After`. Business responses are decoded first, which lets the surrounding service preserve a meaningful rejected request instead of turning it into an unrelated server error.

Run the focused decision test from the repository root:

```bash
python3 -m pytest -q
```

The test input is player `player-7`, current session `checkout`, and three active sessions. The expected result keeps `checkout` and revokes `phone` plus `tablet`. The runnable command for a real account is:

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_session_inventory.py player-7 checkout
```

It prints JSON containing the kept session and the revoked session IDs. The API key is read at process start and is never stored in the source.

## Moving off the incumbent session table

For a storefront migration, first dual-read a player's active sessions and compare the device list in an internal review environment. Then switch the account page to this service while leaving the incumbent `auth0/in-house session table` available for the same observation window. The cutover checklist is: verify player identity mapping, confirm the current checkout session ID is carried through, exercise one revoke from the account page, and record the returned IDs for support.

Rollback is a configuration change: point the account page back to the incumbent read and revoke path, stop issuing new session operations through this service, and retain the last comparison records for reconciliation. Player assets, live events, and moderation queue items stay separate from session state, so moving the account workflow does not alter those records.

## What to extend next

The models are deliberately local. A production adapter can attach `PlayerAsset`, `LiveEvent`, and `ModerationQueueItem` to the storefront's existing persistence layer while keeping the session decision and its test unchanged. The example stops at the session workflow and does not pretend to be a complete game identity system.

## License

MIT

## Setting up for real use: Game Session Inventory Python

Above is the happy path. The production checklist: The details below apply to Game Session Inventory Python.

**Account & key**

**Game Session Inventory Python:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.
