import argparse, json
from session_inventory import configured_auth, demo_payload, sign_out_other_devices

def main() -> None:
    parser = argparse.ArgumentParser(description="Keep the active game checkout signed in and revoke other devices.")
    parser.add_argument("player_id")
    parser.add_argument("current_session_id")
    args = parser.parse_args()
    print(json.dumps(demo_payload(sign_out_other_devices(configured_auth(), args.player_id, args.current_session_id)), indent=2))

if __name__ == "__main__":
    main()
