import importlib.util
import json
import stat
from pathlib import Path


def load_configurer():
    path = Path(__file__).parents[2] / "scripts/dev/configure-google.py"
    spec = importlib.util.spec_from_file_location("configure_google", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def test_google_configurer_writes_ignored_owner_only_env(tmp_path, monkeypatch):
    monkeypatch.delenv("CQ_ORIGIN", raising=False)
    callback = "http://localhost:3000/api/v1/auth/google/callback"
    client = tmp_path / "client.json"
    client.write_text(
        json.dumps(
            {
                "web": {
                    "client_id": "client.apps.googleusercontent.com",
                    "client_secret": "GOCSPX-test",
                    "redirect_uris": [callback],
                }
            }
        )
    )

    configured = load_configurer().configure(client, tmp_path)

    assert configured == callback
    content = (tmp_path / ".env").read_text()
    assert "CQ_GOOGLE_CLIENT_ID='client.apps.googleusercontent.com'" in content
    assert "CQ_GOOGLE_CLIENT_SECRET='GOCSPX-test'" in content
    assert stat.S_IMODE((tmp_path / ".env").stat().st_mode) == 0o600


def test_google_configurer_rejects_wrong_client_type_and_callback(tmp_path):
    module = load_configurer()
    installed = tmp_path / "installed.json"
    installed.write_text(json.dumps({"installed": {"client_id": "not-web", "client_secret": "secret"}}))
    try:
        module.configure(installed, tmp_path)
    except ValueError as error:
        assert "Web application" in str(error)
    else:
        raise AssertionError("Desktop OAuth clients must be rejected")

    wrong_callback = tmp_path / "wrong.json"
    wrong_callback.write_text(
        json.dumps(
            {
                "web": {
                    "client_id": "client.apps.googleusercontent.com",
                    "client_secret": "GOCSPX-test",
                    "redirect_uris": ["http://localhost:8000/callback"],
                }
            }
        )
    )
    try:
        module.configure(wrong_callback, tmp_path)
    except ValueError as error:
        assert "http://localhost:3000/api/v1/auth/google/callback" in str(error)
    else:
        raise AssertionError("Unregistered CivicQuest callback must be rejected")
