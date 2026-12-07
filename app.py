import json
import sys

from email_notice import assemble_email
from sms_notice import assemble_sms


def main():
    channel = sys.argv[1] if len(sys.argv) == 2 else None
    if channel == "ping":
        print("ready")
        return 0
    if channel not in ("email", "sms"):
        print("unknown channel", file=sys.stderr)
        return 2
    try:
        settings = json.load(sys.stdin)
    except ValueError:
        print("invalid settings JSON", file=sys.stderr)
        return 2
    if not isinstance(settings, dict):
        print("settings must be an object", file=sys.stderr)
        return 2
    print(assemble_email(settings) if channel == "email" else assemble_sms(settings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
