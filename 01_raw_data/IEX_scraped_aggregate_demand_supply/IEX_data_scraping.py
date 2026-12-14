import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, ElementClickInterceptedException, TimeoutException

# Configure Chrome Options
options = Options()
# options.add_argument("--headless")  # Uncomment to run in background
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(options=options)

# Target URL with pre-filtered parameters
url = "https://www.iexindia.com/market-data/day-ahead-market/aggregate-demand-supply?date=01-08-2026&fromTime=00%3A00-00%3A15&toTime=23%3A45-24%3A00"

all_records = []

try:
    driver.get(url)
    wait = WebDriverWait(driver, 15)
    page_count = 1

    while True:
        # Wait until table rows are visible on the DOM
        wait.until(EC.presence_of_element_located((By.XPATH, "//table//tbody/tr")))
        rows = driver.find_elements(By.XPATH, "//table//tbody/tr")

        # Save standard reference to check for page updates later
        first_row_before = rows[0] if rows else None

        # Extract data from current table view
        for row in rows:
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) >= 4:
                all_records.append({
                    "Time Block": cols[0].text.strip(),
                    "Price (in Rs./MWh)": cols[1].text.strip(),
                    "Buy / Demand (in MW)": cols[2].text.strip(),
                    "Sell / Supply (in MW)": cols[3].text.strip()
                })

        print(f"Scraped Page {page_count} - {len(rows)} rows found")

        # Locate the active "Next" button
        try:
            next_button = driver.find_element(
                By.XPATH, 
                "//li[contains(@class, 'next') and not(contains(@class, 'disabled'))]/a | "
                "//button[contains(@aria-label, 'Next') and not(@disabled)] | "
                "//a[contains(@class, 'page-link') and (text()='›' or contains(text(), 'Next'))]"
            )

            # Scroll into center view to avoid overlapping overlays
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
            
            try:
                next_button.click()
            except ElementClickInterceptedException:
                driver.execute_script("arguments[0].click();", next_button)

            # Wait for previous DOM rows to detach before continuing
            if first_row_before:
                try:
                    wait.until(EC.staleness_of(first_row_before))
                except TimeoutException:
                    time.sleep(2)

            page_count += 1

        except NoSuchElementException:
            print("Reached the final page.")
            break

finally:
    driver.quit()

# Convert collected records to a DataFrame
df = pd.DataFrame(all_records)
print(f"\nTotal Records Collected: {len(df)}")
print(df)
