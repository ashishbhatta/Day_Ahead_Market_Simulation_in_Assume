import time
import pandas as pd

from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def fetch_iex_january_2026(output_filename=str(Path(__file__).resolve().parent / "IEX_DAM_January_2026.csv")):

    url = (
        "https://www.iexindia.com/market-data/day-ahead-market/market-snapshot"
        "?interval=ONE_FOURTH_HOUR"
        "&dp=SELECT_RANGE"
        "&showGraph=false"
        "&toDate=31-01-2026"
        "&fromDate=01-01-2026"
    )

    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 30)

    try:

        print("Opening IEX...")
        driver.get(url)

        time.sleep(5)

        # Wait for table rows
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//table//tbody/tr")
            )
        )

        time.sleep(3)

        # --------------------------------------------------
        # Extract headers
        # --------------------------------------------------

        header_elements = driver.find_elements(
            By.XPATH,
            "//table//thead//th"
        )

        headers = [
            h.text.strip()
            for h in header_elements
            if h.text.strip()
        ]

        print("Headers:")
        print(headers)

        # --------------------------------------------------
        # Extract table rows
        # --------------------------------------------------

        all_records = []

        rows = driver.find_elements(
            By.XPATH,
            "//table//tbody/tr"
        )

        print(f"Rows found on current page: {len(rows)}")

        for row in rows:

            cells = row.find_elements(By.XPATH, "./td")

            values = [
                cell.text.strip()
                for cell in cells
            ]

            if not any(values):
                continue

            record = {}

            for i, value in enumerate(values):

                if i < len(headers):
                    column = headers[i]
                else:
                    column = f"Column_{i+1}"

                record[column] = value

            all_records.append(record)

        # --------------------------------------------------
        # Convert to DataFrame
        # --------------------------------------------------

        df = pd.DataFrame(all_records)

        print("\nData extracted:")
        print(df.head())

        print("\nColumns:")
        print(df.columns.tolist())

        print("\nNumber of records:")
        print(len(df))

        # --------------------------------------------------
        # Save
        # --------------------------------------------------

        df.to_csv(
            output_filename,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"\nSaved successfully to: {output_filename}"
        )

        return df

    finally:

        driver.quit()


if __name__ == "__main__":

    df = fetch_iex_january_2026()
