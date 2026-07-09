from __future__ import annotations

from pathlib import Path
from typing import Any


SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def build_video_body(
    title: str,
    description: str,
    tags: list[str],
    privacy: str,
    publish_at: str | None,
) -> dict[str, Any]:
    if privacy not in {"private", "unlisted", "public"}:
        raise ValueError("YouTube privacy không hợp lệ.")
    if publish_at and privacy != "private":
        raise ValueError("Video đặt lịch phải có trạng thái private.")
    status: dict[str, Any] = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status["publishAt"] = publish_at
    return {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags,
            "categoryId": "22",
        },
        "status": status,
    }


class YouTubeUploader:
    def __init__(self, client_secrets: str | Path, token_path: str | Path) -> None:
        self.client_secrets = Path(client_secrets)
        self.token_path = Path(token_path)

    def _credentials(self):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow

        credentials = None
        if self.token_path.exists():
            credentials = Credentials.from_authorized_user_file(
                str(self.token_path),
                SCOPES,
            )
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        if not credentials or not credentials.valid:
            if not self.client_secrets.exists():
                raise FileNotFoundError(
                    f"Không tìm thấy YouTube OAuth client: {self.client_secrets}"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.client_secrets),
                SCOPES,
            )
            credentials = flow.run_local_server(port=0)
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_path.write_text(credentials.to_json(), encoding="utf-8")
        return credentials

    def upload(
        self,
        video: str | Path,
        *,
        title: str,
        description: str,
        tags: list[str],
        privacy: str = "private",
        publish_at: str | None = None,
    ) -> str:
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        body = build_video_body(title, description, tags, privacy, publish_at)
        service = build("youtube", "v3", credentials=self._credentials())
        request = service.videos().insert(
            part="snippet,status",
            body=body,
            media_body=MediaFileUpload(
                str(video),
                mimetype="video/mp4",
                resumable=True,
            ),
        )
        response = None
        while response is None:
            _, response = request.next_chunk()
        video_id = response.get("id")
        if not video_id:
            raise RuntimeError("YouTube không trả về video ID.")
        return f"https://youtu.be/{video_id}"
