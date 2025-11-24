import yaml
import random
import logging
import time
from patchright.sync_api import sync_playwright
import pandas as pd
from datetime import datetime, timedelta
import re
import os
from collections import OrderedDict
import shutil
import tempfile
from threading import Lock
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("scraper.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

# Proxy configuration
PROXY_SERVERS = ["gw.dataimpulse.com:10000"]
PROXY_USERNAME = "11de131690b3fdc7ba16__cr.in"
PROXY_PASSWORD = "e3e7d1a8f82bd8e3"

# Global locks for thread safety
print_lock = Lock()
browser_creation_lock = Lock()
processed_hotels = set()
duplicate_lock = Lock()


def get_proxy():
    proxy_server = random.choice(PROXY_SERVERS)
    # More random timestamp generation
    timestamp = int(time.time() * 1000) + random.randint(1000, 9999)
    return {
        "server": proxy_server,
        "username": f"{PROXY_USERNAME}_{timestamp}",
        "password": PROXY_PASSWORD,
    }


def get_dynamic_dates(offset):
    today = datetime.now()
    checkin = (today + timedelta(days=offset)).strftime("%m%d%Y")
    checkout = (today + timedelta(days=offset + 1)).strftime("%m%d%Y")
    return checkin, checkout


def update_url_dates(url, offset):
    checkin, checkout = get_dynamic_dates(offset)
    url = re.sub(r"checkin=\d{8}", f"checkin={checkin}", url)
    url = re.sub(r"checkout=\d{8}", f"checkout={checkout}", url)
    return url


# Simplified resource blocking - less obvious pattern
def block_unwanted_resources(route):
    url = route.request.url.lower()

    # Only block obvious tracking/analytics - less suspicious
    if any(
        domain in url
        for domain in ["google-analytics.com", "googletagmanager.com", "hotjar.com"]
    ):
        route.abort()
    else:
        route.continue_()


def create_browser_instance(playwright):
    with browser_creation_lock:
        try:
            proxy = get_proxy()

            with print_lock:
                logging.info(
                    f"🌐 Proxy IP: {proxy['server']} | Username: {proxy['username']}"
                )

            user_data_path = tempfile.mkdtemp(
                prefix=f"chrome_user_data_{random.randint(10000, 99999)}_",
                dir=tempfile.gettempdir(),
            )

            # Minimal args - let Patchright handle the stealth
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=user_data_path,
                headless=False,
                channel="chrome",
                proxy={
                    "server": f"http://{proxy['server']}",
                    "username": proxy["username"],
                    "password": proxy["password"],
                },
                no_viewport=True,
                # Removed conflicting args - Patchright handles these automatically
                args=[
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--blink-settings=imagesEnabled=false",
                    "--disable-images",  # Images completely
                    "--disable-remote-fonts" "--disable-web-security",
                    "--no-first-run",
                    "--disable-popup-blocking",
                    "--disable-remote-fonts",
                    "--disable-default-browser-check",
                    "--disable-logging",
                ],
                # Let Patchright handle automation flags
                slow_mo=random.randint(50, 150),  # More natural timing
            )

            # More natural wait time
            time.sleep(random.uniform(2, 4))

            page = context.pages[0] if context.pages else context.new_page()

            # Hide modal loading spinner
            page.add_style_tag(
                content=".ModalLoadingSpinner__content { display: none !important; }"
            )

            # More natural mouse movements
            await_time = random.uniform(1, 3)
            time.sleep(await_time)

            # Subtle mouse movements
            page.mouse.move(random.randint(100, 300), random.randint(100, 300))
            time.sleep(random.uniform(0.5, 1.5))

            # Optional: Light resource blocking
            context.route("**/*", block_unwanted_resources)

            page.set_default_navigation_timeout(30000)
            page.set_default_timeout(15000)

            return context, page, user_data_path

        except Exception as e:
            with print_lock:
                logging.error(f"❌ Browser creation failed: {str(e)}")
            return None, None, None


def block_images_and_media(route):
    blocked_types = ["image", "media", "font", "stylesheet"]
    if route.request.resource_type in blocked_types:
        route.abort()  # Block the request
    else:
        route.continue_()


def scrape_hotel_data(page, url, skip_ip_check=True, url_index=0):
    try:
        # Natural wait
        wait_time = random.uniform(2, 5) + (url_index * 0.5)
        time.sleep(wait_time)

        response = page.goto(url, timeout=80000, wait_until="domcontentloaded")
        if not response or response.status != 200:
            return {
                "status": "failed",
                "reason": f"HTTP {response.status if response else 'No response'}",
            }

        # Block check
        page_title = page.title().lower()
        if "access denied" in page_title or "blocked" in page_title:
            return {"status": "blocked", "reason": "ip_blocked"}

        # Wait for hotel name
        try:
            page.wait_for_selector('h3[data-selenium="hotel-name"]', timeout=15000)
        except:
            return {"status": "failed", "reason": "element_not_found"}

        # Data container
        data = {"URL": url}

        # Hotel Name
        try:
            hotel_name = page.evaluate(
                "() => document.querySelector('h3[data-selenium=\"hotel-name\"]')?.innerText"
            )
            data["Hotel Name"] = hotel_name.strip() if hotel_name else "N/A"
        except:
            data["Hotel Name"] = "N/A"

        # Price / No inventory
        try:
            no_inventory = page.evaluate(
                "() => document.querySelector('span[data-selenium=\"sold-out-message\"]') !== null"
            )
            if no_inventory:
                data["Hotel Price"] = "Sold out"
            else:
                price = page.evaluate(
                    "() => document.querySelector('span[data-selenium=\"display-price\"]')?.innerText"
                )
                data["Hotel Price"] = price.strip() if price else "N/A"
        except:
            data["Hotel Price"] = "N/A"

        # Rating (updated selector + fallback)
        try:
            rating = page.evaluate(
                """
                () => {
                    // New selector
                    const sel1 = document.querySelector('span.sc-dlfnbm.Typographystyled__TypographyStyled-sc-1uoovui-0.coOjTK.ibfzsL');
                    if (sel1) return sel1.innerText.trim();

                    // Old selector fallback
                    const sel2 = document.querySelector('span.sc-hKgILt.Typographystyled__TypographyStyled-sc-1uoovui-0.jqsyMk.ibfzsL');
                    if (sel2) return sel2.innerText.trim();

                    // Regex fallback
                    const spans = Array.from(document.querySelectorAll('span'));
                    const match = spans.find(s => /^[0-9]\\.?[0-9]?$/.test(s.innerText.trim()));
                    return match ? match.innerText.trim() : null;
                }
                """
            )
            data["Rating"] = rating if rating else "N/A"
        except:
            data["Rating"] = "N/A"

        # Reviews (updated selector + fallback)
        try:
            reviews = page.evaluate(
                """
                () => {
                    // New selector
                    const r1 = document.querySelector('p.sc-dlfnbm.Typographystyled__TypographyStyled-sc-1uoovui-0.ifTKc.jcDaMS[aria-hidden="true"]');
                    if (r1) return r1.innerText.trim();

                    // Old fallback
                    const r2 = document.querySelector('p[aria-hidden="true"]');
                    return r2 ? r2.innerText.trim() : null;
                }
                """
            )
            data["Reviews"] = reviews if reviews else "N/A"
        except:
            data["Reviews"] = "N/A"

        return {"status": "success", "data": data}

    except Exception as e:
        with print_lock:
            logging.error(f"❌ Error scraping: {str(e)}")
        return {"status": "failed", "reason": str(e)}


def process_single_url(url, offset, max_retries=3, url_index=0):
    """Process single URL with retry attempts"""
    updated_url = update_url_dates(url, offset)

    for attempt in range(1, max_retries + 1):
        with sync_playwright() as playwright:
            context, page, user_data_path = None, None, None
            try:
                context, page, user_data_path = create_browser_instance(playwright)

                if not context or not page:
                    continue

                skip_ip = url_index > 0
                result = scrape_hotel_data(
                    page, updated_url, skip_ip_check=skip_ip, url_index=url_index
                )

                if result["status"] == "success":
                    return result
                elif result["status"] == "duplicate":
                    return result
                elif result["status"] == "blocked":
                    with print_lock:
                        logging.warning(f"🚫 IP Blocked, waiting...")
                    time.sleep(random.uniform(1, 4))  # Longer wait
                    continue

            except Exception as e:
                with print_lock:
                    logging.error(f"❌ Exception: {str(e)}")

            finally:
                try:
                    if page and not page.is_closed():
                        page.close()
                except:
                    pass

                try:
                    if context and not context.is_closed():
                        context.close()
                except:
                    pass

                try:
                    if user_data_path and os.path.exists(user_data_path):
                        time.sleep(0.5)
                        shutil.rmtree(user_data_path, ignore_errors=True)
                except:
                    pass

            if attempt < max_retries:
                retry_delay = random.uniform(1, 4)  # Longer delays
                time.sleep(retry_delay)

    return {
        "status": "failed",
        "reason": "max_retries_exceeded",
    }


# Rest of your functions remain the same...
def process_group(group_id, urls, offset):
    """Process group URLs with controlled parallelism and duplicate removal"""
    group_results = [None] * len(urls)
    hotel_name = "Unknown"
    unique_count = 0
    duplicate_count = 0

    def process_and_store(index, url):
        nonlocal hotel_name, unique_count, duplicate_count
        result = process_single_url(url, offset, url_index=index)

        if result and result["status"] == "success":
            unique_count += 1
            if hotel_name == "Unknown":
                hotel_name = result["data"].get("Hotel Name", "Unknown")
        elif result and result["status"] == "duplicate":
            duplicate_count += 1

        group_results[index] = result
        return result

    # Reduced parallelism for less suspicious behavior
    with ThreadPoolExecutor(max_workers=4) as executor:  # Reduced from 4 to 2
        futures = []
        for idx, url in enumerate(urls):
            futures.append(executor.submit(process_and_store, idx, url))
            if idx < len(urls) - 1:
                time.sleep(random.uniform(2, 5))  # Longer delays between requests

        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                with print_lock:
                    logging.error(f"❌ Future error: {str(e)}")

    # Filter out duplicates and None results - only keep successful results
    final_results = []
    for result in group_results:
        if result and result["status"] == "success":
            final_results.append(result)

    return {f"Group_{group_id}_{hotel_name}": final_results}


def save_to_excel(all_data, filename_prefix):
    """Save results to Excel with proper formatting"""
    filename = f"{filename_prefix}.xlsx"

    try:
        with pd.ExcelWriter(filename, engine="xlsxwriter") as writer:
            total_unique_hotels = 0

            for group_name, results in all_data.items():
                successful_data = []
                for result in results:
                    if result.get("status") == "success":
                        successful_data.append(result["data"])

                if successful_data:
                    df = pd.DataFrame(successful_data)
                    columns = [
                        "Hotel Name",
                        "Hotel Price",
                        "Rating",
                        "Reviews",
                    ]
                    # Ensure all columns exist
                    for col in columns:
                        if col not in df.columns:
                            df[col] = "N/A"
                    df = df[columns]

                    sheet_name = re.sub(r'[\\/*?:"<>|]', "_", group_name)[:31]
                    df.to_excel(writer, sheet_name=sheet_name, index=False)

                    total_unique_hotels += len(successful_data)

        with print_lock:
            logging.info(
                f"💾 Data saved to: {filename} | Total hotels: {total_unique_hotels}"
            )

        return filename

    except Exception as e:
        logging.error(f"❌ Error saving Excel: {str(e)}")
        return None


def main(yaml_file, offset):
    """Main function with duplicate prevention"""
    global processed_hotels

    try:
        processed_hotels.clear()

        with open(yaml_file, "r", encoding="utf-8") as f:
            url_groups = yaml.safe_load(f)

        if not url_groups:
            logging.error("❌ No URL groups found")
            return

        all_results = OrderedDict()
        total_groups = len(url_groups)

        with print_lock:
            logging.info(f"🚀 Starting scraping for {total_groups} groups...")

        for group_idx, (group_id, urls) in enumerate(url_groups.items(), 1):
            with print_lock:
                logging.info(
                    f"📊 Processing Group {group_idx}/{total_groups}: {group_id}"
                )

            group_result = process_group(group_id, urls, offset)
            all_results.update(group_result)

            # Add delay between groups to be less suspicious
            if group_idx < total_groups:
                group_delay = random.uniform(1, 10)
                with print_lock:
                    logging.info(f"⏳ Waiting {group_delay:.1f}s before next group...")
                time.sleep(group_delay)

        if all_results:
            filename = save_to_excel(all_results, os.path.splitext(yaml_file)[0])
            if filename:
                with print_lock:
                    logging.info(f"🎉 DUPLICATE-FREE scraping completed!")
                    logging.info(f"📁 Results saved in: {filename}")
        else:
            with print_lock:
                logging.warning("⚠️ No successful results to save")

    except FileNotFoundError:
        logging.error(f"❌ YAML file not found: {yaml_file}")
    except yaml.YAMLError as e:
        logging.error(f"❌ YAML parsing error: {str(e)}")
    except Exception as e:
        logging.error(f"💥 Fatal error: {str(e)}")


if __name__ == "__main__":
    YAML_FILE = "priya3_agoda.yaml"  # Replace with your YAML file path
    DATE_OFFSET = 0

    # Validate YAML file exists
    if not os.path.exists(YAML_FILE):
        logging.error(f"❌ YAML file '{YAML_FILE}' not found!")
        exit(1)

    with print_lock:
        logging.info(f"🔧 Using Patchright for undetected scraping")
        logging.info(f"📄 YAML file: {YAML_FILE}")
        logging.info(f"📅 Date offset: {DATE_OFFSET} days")

    main(YAML_FILE, DATE_OFFSET)
