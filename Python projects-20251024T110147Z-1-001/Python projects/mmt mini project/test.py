# scrapping.py
from seleniumbase import SB
from openpyxl import Workbook
import time

def scrape_mmt_hotels(url):
    print("🔍 Scraping started...")
# ===== Proxy setup =====
    PROXY_USER = "11de131690b3fdc7ba16__cr.in"           # 👉 apna username daal
    PROXY_PASS = "57b6c7fc972dccb0"           # 👉 apna password daal
    PROXY_HOST = "gw.dataimpulse.com"  # 👉 proxy host
    PROXY_PORT = "823"               # 👉 proxy port
    proxy_full = f"{PROXY_USER}:{PROXY_PASS}@{PROXY_HOST}:{PROXY_PORT}"
    # ========================

    # ---- Start browser with proxy ----
    with SB(uc=True, headless=False, proxy=proxy_full, test=False) as sb:
        sb.open(url)
        sb.sleep(50)

        # ---- Remove login popup if any ----
        try:
            sb.driver.execute_script("""
                document.querySelectorAll('[class*="modal"],[class*="overlay"],[class*="login"],[id*="login"],[class*="backdrop"]').forEach(el => el.remove());
            """)
        except:
            pass

        # ---- Scroll to load hotels ----
        print("📜 Scrolling to load hotels...")
        last_height = sb.driver.execute_script("return document.body.scrollHeight")
        while True:
            sb.scroll_to_bottom()
            sb.sleep(3)
            new_height = sb.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

        # ---- Scrape hotel names & prices ----
        print("🔎 Extracting hotel data...")
        hotels_data = []

        # wait for hotels to load
        sb.sleep(6)
        # sb.wait_for_element_visible("p.latoBlack.blackText.font20", timeout=25)

        names = sb.find_elements("p.latoBlack.blackText.font20")
        prices = sb.find_elements("p.priceText.latoBlack.font22.blackText.appendBottom5")

        # alternate selectors (in case MMT changes structure)
        # if not names:
        #     names = sb.find_elements("h4.latoBlack.blackText.font20")
        # if not prices:
        #     prices = sb.find_elements("span.latoBlack.appendBottom5")

        for name, price in zip(names, prices):
            hotel_name = name.text.strip()
            hotel_price = price.text.strip()
            if hotel_name and hotel_price:
                hotels_data.append((hotel_name, hotel_price))
                print(f"{hotel_name} → {hotel_price}")

    # ---- Save data to Excel ----
    wb = Workbook()
    ws = wb.active
    ws.title = "MMT Hotels"
    ws.append(["Hotel Name", "Price"])
    for row in hotels_data:
        ws.append(row)

    for col_cells in ws.columns:
        length = max(len(str(cell.value)) if cell.value else 0 for cell in col_cells)
        ws.column_dimensions[col_cells[0].column_letter].width = length + 2

    wb.save("scraped_hotels.xlsx")
    print("📁 Saved to scraped_hotels.xlsx ✅")

# ---- Run ----
if __name__ == "__main__":
    url = input("🔗 Enter MakeMyTrip hotel listing URL: ").strip()
    scrape_mmt_hotels(url)
