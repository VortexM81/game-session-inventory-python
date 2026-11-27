from session_inventory import SessionView, sign_out_other_devices

class FakeAuth:
    def __init__(self):
        self.revoked = []
    def list_sessions(self, user_id):
        return [SessionView("checkout", "Safari", "2026-10-25T10:00:00Z"),
                SessionView("phone", "Phone", "2026-10-25T09:00:00Z"),
                SessionView("tablet", "Tablet", "2026-10-25T08:00:00Z")]
    def revoke_session(self, session_id):
        self.revoked.append(session_id)

def test_sign_out_other_devices_keeps_current_checkout():
    auth = FakeAuth()
    decision = sign_out_other_devices(auth, "player-7", "checkout")
    assert decision.kept_session_id == "checkout"
    assert decision.revoked_session_ids == ("phone", "tablet")
    assert auth.revoked == ["phone", "tablet"]
