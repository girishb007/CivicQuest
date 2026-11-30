"""Import a Google Web application OAuth client into the local, ignored .env."""
import argparse
import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def configure(client_path: Path, root: Path = ROOT):
    data = json.loads(client_path.read_text())
    client = data.get("web", {})
    client_id, secret = client.get("client_id"), client.get("client_secret")
    if not isinstance(client_id, str) or not isinstance(secret, str) or not client_id or not secret:
        raise ValueError("Download credentials for an OAuth client of type Web application.")
    target = root / ".env"
    content = target.read_text() if target.exists() else ""
    # Match the environment precedence used by the API's settings loader.
    origin = os.environ.get("CQ_ORIGIN", "http://localhost:3000")
    for line in content.splitlines():
        match = re.match(r"^\s*(?:export\s+)?CQ_ORIGIN\s*=\s*(.*?)\s*$", line)
        if match and "CQ_ORIGIN" not in os.environ:
            origin = match[1].strip("\"'")
    callback = origin.rstrip("/") + "/api/v1/auth/google/callback"
    if callback not in client.get("redirect_uris", []):
        raise ValueError(f"Register {callback} as an authorized redirect URI, then download the JSON again.")
    for key, value in {"CQ_GOOGLE_CLIENT_ID": client_id, "CQ_GOOGLE_CLIENT_SECRET": secret}.items():
        if any(char in value for char in "\r\n'\\"):
            raise ValueError("Invalid credential format.")
        entry = f"{key}='{value}'"
        pattern = rf"(?m)^\s*(?:export\s+)?{key}\s*=[^\r\n]*"
        if re.search(pattern, content):
            content = re.sub(pattern, lambda _: entry, content)
        else:
            content = content.rstrip("\n") + ("\n" if content else "") + entry + "\n"
    # Replace atomically with owner-only permissions; never print credentials.
    descriptor, temporary = tempfile.mkstemp(prefix=".env.", dir=root)
    try:
        with os.fdopen(descriptor, "w") as stream:
            stream.write(content)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return callback


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client_json", type=Path)
    args = parser.parse_args()
    try:
        callback = configure(args.client_json.expanduser())
    except (OSError, ValueError, TypeError, AttributeError):
        parser.exit(1, "Could not import credentials. Use a Google Web application client JSON with the configured callback URI. No credentials were printed.\n")
    print(f"Google credentials saved to .env. Callback: {callback}")
    print("Docker Compose: docker compose up -d --no-build --force-recreate api worker")
    print("Native runtime: python3 scripts/dev/start-native.py --restart-api")
