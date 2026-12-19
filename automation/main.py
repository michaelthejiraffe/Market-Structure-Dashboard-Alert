import json
import os
from datetime import date, timedelta

import gspread
import pandas as pd
import yfinance as yf
from google.oauth2.service_account import Credentials

GOOGLE_SHEETS_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
HISTORY_WORKSHEET_TITLE = "History"
LOSER_WORKSHEET_TITLE = "topLosers"
YAHOO_DATA_COLUMNS = (
    "symbol",
    "shortName",
    "regularMarketPrice",
    "regularMarketChange",
    "regularMarketChangePercent",
    "regularMarketVolume",
    "marketCap",
)
HISTORY_HEADERS = ("Trading Date", *YAHOO_DATA_COLUMNS)


def get_biggest_losers(count: int  = 100):
    response = yf.screen("day_losers", count = count)
    quotes = response.get("quotes", [])
    data = pd.DataFrame(quotes)
    return data.reindex(columns = YAHOO_DATA_COLUMNS)

def previous_weekday(day: date) -> date:
    """Return the weekday before day, skipping Saturday and Sunday."""
    previous_day = day - timedelta(days=1)
    while previous_day.weekday() >= 5:
        previous_day -= timedelta(days=1)
    return previous_day


def get_top_gainers(count: int = 100) -> pd.DataFrame:
    response = yf.screen("day_gainers", count=count)
    quotes = response.get("quotes", [])
    data = pd.DataFrame(quotes)

    return data.reindex(columns=YAHOO_DATA_COLUMNS)


def upload_to_google_sheet(data: pd.DataFrame, trading_date: date, headers_title : str ) -> None:
    """Append new ticker/date rows to the history worksheet."""
    service_account_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    spreadsheet_id = "11Hc29bHT53LxOeBtn_M6upwW3O6cAVFuizI0L-83WoM"
    if not service_account_json:
        raise RuntimeError("Set the GOOGLE_SERVICE_ACCOUNT_JSON environment variable.")
    if not spreadsheet_id:
        raise RuntimeError("Set the GOOGLE_SHEET_ID environment variable.")
    missing_columns = [
        column for column in YAHOO_DATA_COLUMNS if column not in data.columns
    ]
    if missing_columns:
        raise ValueError(
            "Cannot upload data missing required columns: "
            + ", ".join(missing_columns)
        )

    service_account_info = json.loads(service_account_json)
    credentials = Credentials.from_service_account_info(
        service_account_info,
        scopes=GOOGLE_SHEETS_SCOPES,
    )
    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(spreadsheet_id)

    headers = list(HISTORY_HEADERS)
    try:
        worksheet = spreadsheet.worksheet(headers_title)
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(
            title=headers_title,
            rows="1000",
            cols=str(len(headers)),
        )

    existing_rows = worksheet.get_all_values()
    if not existing_rows:
        worksheet.update(
            values=[headers],
            range_name="A1",
            value_input_option="RAW",
        )
    elif existing_rows[0] != headers:
        raise ValueError(
            f"The {HISTORY_WORKSHEET_TITLE!r} worksheet headers must be: "
            f"{', '.join(headers)}"
        )

    clean_data = (
        data.reindex(columns=YAHOO_DATA_COLUMNS)
        .dropna(subset=["symbol"])
        .drop_duplicates(subset=["symbol"])
    )
    clean_data = clean_data.astype(object).where(pd.notna(clean_data), "")
    trading_date_text = trading_date.isoformat()
    new_rows = []
    for record in clean_data.to_dict(orient="records"):
        symbol = str(record["symbol"]).strip().upper()
        if not symbol:
            continue
        new_rows.append(
            [trading_date_text, *[record[column] for column in YAHOO_DATA_COLUMNS]]
        )

    if new_rows:
        worksheet.append_rows(new_rows, value_input_option="RAW")



def main() -> None:
    gainers = get_top_gainers() 
    print(gainers.to_string(index=False)) 
    upload_to_google_sheet(gainers, trading_date=previous_weekday(date.today()), headers_title=HISTORY_WORKSHEET_TITLE)
    losers = get_biggest_losers()
    upload_to_google_sheet(losers, trading_date=previous_weekday(date.today()), headers_title=LOSER_WORKSHEET_TITLE)




if __name__ == "__main__":
    main()


print(get_biggest_losers())