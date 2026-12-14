import json
import os
import gspread
from google.oauth2.service_account import Credentials


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_worksheet():
    creds_raw = os.environ["GOOGLE_SHEETS_CREDENTIALS_JSON"]
    sheet_id = os.environ["GOOGLE_SHEET_ID"]
    creds_info = json.loads(creds_raw)
    creds = Credentials.from_service_account_info(creds_info, scopes=SCOPES)
    client = gspread.authorize(creds)
    spreadsheet = client.open_by_key(sheet_id)
    return spreadsheet.worksheet("Historial")


def fetch_history(ws) -> list[dict]:
    rows = ws.get_all_values()
    header_idx = None
    for idx, row in enumerate(rows):
        if row and row[0].strip().lower() == "fecha":
            header_idx = idx
            break
    if header_idx is None:
        return []

    headers = [h.strip() for h in rows[header_idx]]
    items = []
    for row in rows[header_idx + 1 :]:
        if not any(cell.strip() for cell in row):
            continue
        record = {
            headers[i]: (row[i].strip() if i < len(row) else "")
            for i in range(len(headers))
        }
        items.append(record)
    return items


def append_history_row(ws, row_values: list[str]):
    ws.append_row(row_values, value_input_option="USER_ENTERED")
