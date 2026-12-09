# Python Automation

This repository contains a basic Python automation that runs in GitHub Actions
on pushes, pull requests, and manual workflow dispatches.

Dependencies are listed in `requirements.txt`: `yfinance` for market data and
`gspread` with `google-auth` for Google Sheets access.

## Run locally

```bash
python automation/main.py
```

The automation fetches Yahoo Finance day gainers and appends them to the
spreadsheet's `History` worksheet. It labels the rows with the previous weekday,
skipping weekends but not market holidays. The expected header order is
`Trading Date` in column A, followed by the data columns (`symbol`, `shortName`, `regularMarketPrice`,
`regularMarketChange`, `regularMarketChangePercent`, `regularMarketVolume`, and
`marketCap`). If the worksheet is empty, the script creates this header row.
Each run appends a new snapshot, including when rerun for the same day; repeated
runs therefore create additional rows for the same ticker and trading date. The
`upload_to_google_sheet(data, trading_date)` function can also be called directly
with a pandas DataFrame and its trading date.

The previous-weekday label does not make Yahoo Finance's current `day_gainers`
screener historical. For actual prior-session gainers, the data-fetching logic
must use a historical price source and a defined ticker universe.

## Google Sheets credentials

1. Create a Google service account and download its JSON key.
2. Share the target spreadsheet with the service account's `client_email` and
   grant it Editor access.
3. Copy the spreadsheet ID from its URL:
   `https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit`.
4. In GitHub, open **Settings → Secrets and variables → Actions** and create
   these repository secrets:
   - `GOOGLE_SERVICE_ACCOUNT_JSON`: the full contents of the service-account
     JSON key file.
   - `GOOGLE_SHEET_ID`: the spreadsheet ID.

The workflow maps these secrets to environment variables for the automation.
For local runs in PowerShell, set the same variables in the current terminal
session (keep the key file outside the repository):

```powershell
$env:GOOGLE_SERVICE_ACCOUNT_JSON = Get-Content -Raw "C:\secure\service-account.json"
$env:GOOGLE_SHEET_ID = "your-spreadsheet-id"
python automation\main.py
```

Never commit the service-account key or put its contents in a tracked file.
