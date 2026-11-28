# ==============================================================================
# PREPARATION: INSTALL REQUIRED LIBRARIES (Run once in a separate cell/terminal)
# ==============================================================================
# !pip install -q selenium beautifulsoup4 chromedriver-autoinstaller pandas
# Note for Google Colab users: you may also need:
# !apt-get update -qq && apt-get install -y -qq chromium-chromedriver

import re
import time
import pandas as pd
import chromedriver_autoinstaller
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from IPython.display import display


# ==============================================================================
# 1. INITIALIZE SELENIUM WEBDRIVER
# ==============================================================================
# Automatically install/match ChromeDriver to the installed Chrome version
chromedriver_autoinstaller.install()

# Configure Chrome to run in headless mode (no visible browser window)
chrome_options = Options()
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

driver = webdriver.Chrome(options=chrome_options)
hosting_plans = []

try:
    # ==========================================================================
    # 2. LOAD THE DYNAMIC WEBPAGE
    # ==========================================================================
    # Target InMotion Hosting homepage (or switch to 'https://www.inmotionhosting.com/shared-hosting'
    # if you want the detailed Shared Hosting tier table specifically)
    url = "https://www.inmotionhosting.com/"
    print(f"Loading dynamic webpage: {url}")
    driver.get(url)

    # Wait explicitly for the page body and dynamic JavaScript pricing elements to render
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )
    # Give JavaScript animations/pricing widgets a brief moment to settle
    time.sleep(3)

    # Scroll down to trigger any lazy-loaded hosting plan cards
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 3);")
    time.sleep(2)

    # ==========================================================================
    # 3. PARSE DYNAMICALLY LOADED HTML WITH BEAUTIFULSOUP
    # ==========================================================================
    page_source = driver.page_source
    soup = BeautifulSoup(page_source, "html.parser")

    # ==========================================================================
    # 4. IDENTIFY HOSTING PLAN ELEMENTS & EXTRACT NAME, PRICING, AND FEATURES
    # ==========================================================================
    # InMotion Hosting's card containers typically use classes like 'imh-rostrum-card'
    # or 'pricing-card'. We check multiple common selectors so the script stays resilient.
    plan_cards = soup.select(
        ".imh-rostrum-card, .imh-pricing-card, [class*='pricing-card'], [class*='plan-card']"
    )

    for card in plan_cards:
        # Extract Plan Name (usually inside an h2, h3, or title class)
        name_el = card.select_one("h2, h3, .imh-rostrum-card-title, [class*='title']")
        plan_name = name_el.get_text(strip=True) if name_el else None

        # Extract Pricing (looks for price classes or falls back to regex matching '$X.XX')
        price_el = card.select_one(
            ".imh-rostrum-starting-at-price-discounted, .imh-rostrum-price, [class*='price']"
        )
        if price_el:
            price = re.sub(r"\s+", " ", price_el.get_text(" ", strip=True))
        else:
            price_match = re.search(r"\$\d+(?:\.\d{2})?(?:/mo)?", card.get_text(" ", strip=True))
            price = price_match.group(0) if price_match else "N/A"

        # Extract Features (bullet list items inside <ul><li> or description <p> tags)
        feature_items = [
            li.get_text(" ", strip=True)
            for li in card.select("ul li, .imh-rostrum-sub-title, p")
            if li.get_text(strip=True)
        ]
        # Deduplicate while preserving order
        features_text = " | ".join(dict.fromkeys(feature_items)) if feature_items else "N/A"

        # Keep only valid cards that have a plan name
        if plan_name:
            hosting_plans.append({
                "Plan Name": plan_name,
                "Pricing": price,
                "Features": features_text
            })

    # ==========================================================================
    # 5. STORE AND SAVE THE DATA TO CSV
    # ==========================================================================
    df_plans = pd.DataFrame(hosting_plans).drop_duplicates(subset=["Plan Name"]).reset_index(drop=True)

    output_csv = "inmotion_hosting_plans.csv"
    df_plans.to_csv(output_csv, index=False, encoding="utf-8")

    print(f"\n=== Extraction Complete: {len(df_plans)} Hosting Plans Saved to '{output_csv}' ===")
    display(df_plans)

finally:
    # ==========================================================================
    # 6. CLOSE SELENIUM WEBDRIVER
    # ==========================================================================
    # Always quit the browser inside a `finally` block so background Chrome processes
    # are terminated even if an error occurs during scraping.
    driver.quit()
    print("\nSelenium WebDriver closed cleanly.")