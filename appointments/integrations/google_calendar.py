from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.conf import settings


@dataclass
class GoogleCalendarEvent:
    summary: str
    description: str
    start_time: datetime
    end_time: datetime
    timezone: str = "America/Sao_Paulo"


class GoogleCalendarClient:
    """Wrapper around the Google Calendar API using a service account.

    Expects the service account JSON credentials path in
    ``settings.GOOGLE_SERVICE_ACCOUNT_JSON_PATH``.
    """

    def __init__(self) -> None:
        self._service: Any | None = None

    def _get_service(self) -> Any:
        if self._service is not None:
            return self._service
        credentials_path = getattr(
            settings, "GOOGLE_SERVICE_ACCOUNT_JSON_PATH", None
        )
        if not credentials_path:
            raise RuntimeError(
                "GOOGLE_SERVICE_ACCOUNT_JSON_PATH is not set in settings."
            )
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        creds = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=["https://www.googleapis.com/auth/calendar"],
        )
        self._service = build("calendar", "v3", credentials=creds)
        return self._service

    def create_event(
        self,
        calendar_id: str,
        event: GoogleCalendarEvent,
    ) -> str:
        service = self._get_service()
        body = {
            "summary": event.summary,
            "description": event.description,
            "start": {
                "dateTime": event.start_time.isoformat(),
                "timeZone": event.timezone,
            },
            "end": {
                "dateTime": event.end_time.isoformat(),
                "timeZone": event.timezone,
            },
        }
        created = service.events().insert(calendarId=calendar_id, body=body).execute()
        return created["id"]

    def update_event(
        self,
        calendar_id: str,
        event_id: str,
        event: GoogleCalendarEvent,
    ) -> None:
        service = self._get_service()
        body = {
            "summary": event.summary,
            "description": event.description,
            "start": {
                "dateTime": event.start_time.isoformat(),
                "timeZone": event.timezone,
            },
            "end": {
                "dateTime": event.end_time.isoformat(),
                "timeZone": event.timezone,
            },
        }
        service.events().update(
            calendarId=calendar_id, eventId=event_id, body=body
        ).execute()

    def delete_event(self, calendar_id: str, event_id: str) -> None:
        service = self._get_service()
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
