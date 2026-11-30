# Local Google sign-in

Google sign-in needs a real Google Cloud OAuth client. The local demo does not
include credentials. `GET /api/v1/config` reports `google.enabled: false` until
both credentials are configured and the API has restarted.

1. Open [Google Auth Platform](https://console.cloud.google.com/auth/clients)
   in your Google Cloud project. Complete the application's branding and audience
   configuration if prompted.
2. Create an OAuth client with application type **Web application**. Add this
   exact **Authorized redirect URI**:
   `http://localhost:3000/api/v1/auth/google/callback`.
3. Download the client JSON and keep it outside the repository.
4. From the CivicQuest repository root, run:

   ```sh
   python3 scripts/dev/configure-google.py /path/to/client_secret.json
   ```

5. Reload the credentials in whichever local runtime is serving CivicQuest:

   ```sh
   # Current Docker Compose runtime
   docker compose up -d --no-build --force-recreate api worker

   # Or, when using the native macOS runtime
   python3 scripts/dev/start-native.py --restart-api
   ```

The importer saves only `CQ_GOOGLE_CLIENT_ID` and `CQ_GOOGLE_CLIENT_SECRET` in
the git-ignored root `.env`, preserving other settings. The file is owner-readable
and writable only. Existing process environment values take precedence over `.env`.
You can also set these two variables manually in `.env` and restart the API.

If the OAuth consent screen uses **External** user type and remains in Testing,
add `girishbisane8668@gmail.com` under **Audience → Test users** before trying the
flow. A test-user email is not an OAuth credential and cannot replace the Web
application client ID and client secret.

Reload the profile at **http://localhost:3000/profile** and select **Connect Google**
or **Continue with Google**. Use localhost consistently so the browser session
matches the callback. A successful sign-in returns to the profile with Google
connected. Real account consent is required to verify the complete flow.

Before opening the consent screen, confirm the running API loaded the credentials:

```sh
curl -s http://localhost:3000/api/v1/config
```

The response must contain `"google":{"enabled":true}` and the callback must
exactly match the URI registered in Google Cloud. The callback intentionally goes
through the CivicQuest web origin on port 3000; do not register the private API
port. If the OAuth consent screen is in **Testing**, add each test account under
the Google Auth Platform audience settings.

The callback returns every user-visible outcome to Profile. Cancellation keeps
the local CivicQuest session intact. Expired/already-used state, missing provider
data, unverified email and temporary Google failures show a safe retry message;
provider response text and tokens are never placed in the URL. OAuth state is
bound to the initiating CivicQuest session, expires after ten minutes and can be
used only once.

Common setup checks:

- **Option visible but reports missing credentials:** import the Web application
  client JSON, restart the API, and confirm `google.enabled` is true.
- **Google says redirect URI mismatch:** copy `google.callback_url` from the config
  response into the client's Authorized redirect URIs exactly, including scheme,
  host, port and path.
- **CivicQuest says the session or link expired:** return to Profile and start a
  new attempt in the same browser. Do not switch between `localhost` and
  `127.0.0.1` during one attempt.
- **Google is temporarily unavailable:** retry once provider connectivity has
  recovered. The failed state cannot be replayed, so start from Profile again.

For another origin, set `CQ_ORIGIN` and register that origin plus
`/api/v1/auth/google/callback` in the client before importing. Re-running the native
launcher without `--restart-api` keeps the current API and its cached settings.
The native launcher uses `http://localhost:3000` as its origin.

Reference: [Google's server-side OAuth setup](https://developers.google.com/identity/protocols/oauth2/web-server).
