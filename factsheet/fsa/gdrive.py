"""Where the data lives: a Google Drive folder (default) or a local folder.

Drive credentials come from environment variables (GitHub secrets in the workflow):
  GDRIVE_OAUTH_JSON            {"client_id", "client_secret", "refresh_token"} from tools/gdrive_auth.py (personal Gmail)
  GDRIVE_SERVICE_ACCOUNT_JSON  service-account key; only for a Shared Drive (service accounts have no My Drive quota)
  GDRIVE_FOLDER_ID             optional: use this folder instead of finding / creating "FactsheetML"
The OAuth scope is drive.file: the script sees only files it created, nothing else in the Drive.
"""

import io
import json
import os
import shutil

ROOT_NAME = "FactsheetML"
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
FOLDER = "application/vnd.google-apps.folder"


class LocalStore:
    def __init__(self, root: str):
        self.root = root

    def download(self, name: str, dest: str) -> bool:
        src = os.path.join(self.root, name)
        if not os.path.exists(src):
            return False
        if os.path.abspath(src) != os.path.abspath(dest):
            os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
            shutil.copyfile(src, dest)
        return True

    def upload(self, src: str, name: str):
        dest = os.path.join(self.root, name)
        if os.path.abspath(src) != os.path.abspath(dest):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(src, dest)

    def describe(self):
        return f"local folder {os.path.abspath(self.root)}"


class DriveStore:
    def __init__(self, service, root_id: str = None):
        self.svc = service
        self.root = root_id or self._child(None, ROOT_NAME, FOLDER, create=True)
        self._folders = {"": self.root}

    @classmethod
    def from_env(cls):
        oauth, sa = os.environ.get("GDRIVE_OAUTH_JSON"), os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON")
        if not (oauth or sa):
            return None
        from googleapiclient.discovery import build
        if oauth:
            from google.oauth2.credentials import Credentials
            c = json.loads(oauth)
            creds = Credentials(None, refresh_token=c["refresh_token"], client_id=c["client_id"],
                                client_secret=c["client_secret"], token_uri="https://oauth2.googleapis.com/token",
                                scopes=SCOPES)
        else:
            from google.oauth2 import service_account
            creds = service_account.Credentials.from_service_account_info(json.loads(sa), scopes=SCOPES)
        return cls(build("drive", "v3", credentials=creds, cache_discovery=False), os.environ.get("GDRIVE_FOLDER_ID") or None)

    def _child(self, parent, name, mime=None, create=False):
        q = [f"name = '{name}'", "trashed = false"]
        q.append(f"'{parent}' in parents" if parent else "'root' in parents")
        if mime:
            q.append(f"mimeType = '{mime}'")
        hits = self.svc.files().list(q=" and ".join(q), fields="files(id)", pageSize=10,
                                     supportsAllDrives=True, includeItemsFromAllDrives=True).execute().get("files", [])
        if hits:
            return hits[0]["id"]
        if not create:
            return None
        body = {"name": name, "mimeType": mime or FOLDER, "parents": [parent] if parent else []}
        return self.svc.files().create(body=body, fields="id", supportsAllDrives=True).execute()["id"]

    def _folder(self, path: str, create: bool):
        if path in self._folders:
            return self._folders[path]
        parent = self._folder(os.path.dirname(path), create)
        fid = parent and self._child(parent, os.path.basename(path), FOLDER, create)
        if fid:
            self._folders[path] = fid
        return fid

    def download(self, name: str, dest: str) -> bool:
        folder = self._folder(os.path.dirname(name), create=False)
        fid = folder and self._child(folder, os.path.basename(name))
        if not fid:
            return False
        data = self.svc.files().get_media(fileId=fid, supportsAllDrives=True).execute()
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data if isinstance(data, bytes) else io.BytesIO(data).getvalue())
        return True

    def upload(self, src: str, name: str):
        from googleapiclient.http import MediaFileUpload
        folder = self._folder(os.path.dirname(name), create=True)
        media = MediaFileUpload(src, resumable=os.path.getsize(src) > 5 * 2 ** 20)
        fid = self._child(folder, os.path.basename(name))
        if fid:
            self.svc.files().update(fileId=fid, media_body=media, supportsAllDrives=True).execute()
        else:
            self.svc.files().create(body={"name": os.path.basename(name), "parents": [folder]}, media_body=media,
                                    fields="id", supportsAllDrives=True).execute()

    def describe(self):
        return f"Google Drive folder https://drive.google.com/drive/folders/{self.root}"
