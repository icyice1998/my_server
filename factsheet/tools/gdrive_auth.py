"""One-time: create the GDRIVE_OAUTH_JSON secret for your personal Google Drive.

1. Google Cloud console -> new project -> enable "Google Drive API".
2. OAuth consent screen: External, add yourself as a test user, then PUBLISH the app ("In production"),
   otherwise Google expires the refresh token after 7 days.
3. Credentials -> Create OAuth client ID -> Desktop app -> download JSON as client_secret.json.
4. On your own computer:  pip install google-auth-oauthlib && python gdrive_auth.py client_secret.json
5. Paste the printed one-line JSON into GitHub: Settings -> Secrets and variables -> Actions -> GDRIVE_OAUTH_JSON.
"""

import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "client_secret.json"
    creds = InstalledAppFlow.from_client_secrets_file(path, SCOPES).run_local_server(port=0, prompt="consent")
    print(json.dumps({"client_id": creds.client_id, "client_secret": creds.client_secret,
                      "refresh_token": creds.refresh_token}))
