import json
import unittest
from datetime import date
from unittest.mock import Mock, patch

import pandas as pd

from automation import main


class FakeWorksheet:
    def __init__(self):
        self.rows = []

    def get_all_values(self):
        return self.rows

    def update(self, values, range_name, value_input_option):
        self.rows[0:0] = values

    def append_rows(self, values, value_input_option):
        self.rows.extend(values)


class FakeSpreadsheet:
    def __init__(self, worksheet):
        self.worksheet_instance = worksheet

    def worksheet(self, title):
        return self.worksheet_instance


class UploadToGoogleSheetTests(unittest.TestCase):
    def test_repeated_uploads_append_rows_for_same_trading_date(self):
        worksheet = FakeWorksheet()
        spreadsheet = FakeSpreadsheet(worksheet)
        client = Mock()
        client.open_by_key.return_value = spreadsheet
        data = pd.DataFrame(
            [
                {
                    "symbol": "ABC",
                    "shortName": "Example",
                    "regularMarketPrice": 10,
                    "regularMarketChange": 1,
                    "regularMarketChangePercent": 10,
                    "regularMarketVolume": 1000,
                    "marketCap": 5000,
                }
            ]
        )

        with (
            patch.dict(
                "os.environ",
                {
                    "GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps({}),
                    "GOOGLE_SHEET_ID": "test-sheet",
                },
            ),
            patch.object(main.Credentials, "from_service_account_info"),
            patch.object(main.gspread, "authorize", return_value=client),
        ):
            main.upload_to_google_sheet(data, date(2026, 12, 9))
            main.upload_to_google_sheet(data, date(2026, 12, 9))

        self.assertEqual(len(worksheet.rows), 3)
        self.assertEqual(worksheet.rows[0], list(main.HISTORY_HEADERS))
        self.assertEqual(worksheet.rows[1], worksheet.rows[2])
        self.assertEqual(worksheet.rows[1][0:2], ["2026-12-09", "ABC"])


if __name__ == "__main__":
    unittest.main()
