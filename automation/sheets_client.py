#!/usr/bin/env python3
"""Minimal Google Sheets v4 helper using Service Account JSON from environment."""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_access_token():
    raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        raise RuntimeError(
            "Missing GOOGLE_SERVICE_ACCOUNT_JSON secret. "
            "Add your Google Service Account JSON in GitHub Repository Secrets."
        )
    info = json.loads(raw)
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request

    creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    creds.refresh(Request())
    return creds.token


def _request(method, url, token, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8",
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Google Sheets API HTTP {e.code}: {body[:400]}") from e


def read_range(spreadsheet_id, a1_range, token):
    enc = urllib.parse.quote(a1_range, safe="!':")
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{enc}"
    return _request("GET", url, token).get("values", [])


def batch_update_values(spreadsheet_id, updates, token, value_input="USER_ENTERED"):
    """updates: list of {'range': str, 'values': [[...]]}"""
    if not updates:
        return {}
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values:batchUpdate"
    body = {
        "valueInputOption": value_input,
        "data": updates,
    }
    return _request("POST", url, token, body)


def append_values(spreadsheet_id, a1_range, rows, token, value_input="USER_ENTERED"):
    enc = urllib.parse.quote(a1_range, safe="!':")
    qs = urllib.parse.urlencode({"valueInputOption": value_input, "insertDataOption": "INSERT_ROWS"})
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{enc}:append?{qs}"
    return _request("POST", url, token, {"values": rows})
