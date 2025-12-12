import asyncio
from playwright.async_api import async_playwright
from datetime import datetime, timedelta
import os
import sys

# Configuration
START_DATE = datetime(2025, 11, 11, 0, 0)
END_DATE = datetime(2025, 11, 30, 23, 0)
LAT = "7.60"
LON = "84.62"
ZOOM = "6"
BASE_URL = "https://www.ventusky.com/precipitation-map/3-hours"
OUTPUT_DIR = "frames"

async def run():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    async with async_playwright() as p:
        print("Launching browser...")
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = await context.new_page()

        current_time = START_DATE
        frame_count = 0
        
        # Calculate total frames for progress
        total_seconds = (END_DATE - START_DATE).total_seconds()
        total_steps = int(total_seconds / (3 * 3600)) + 1
        print(f"Total frames to capture: {total_steps}")

        while current_time <= END_DATE:
            # Format time string YYYYMMDD/HHMM
            time_str = current_time.strftime("%Y%m%d/%H00")
            url = f"{BASE_URL}#p={LAT};{LON};{ZOOM}&t={time_str}"
            
            print(f"[{frame_count+1}/{total_steps}] Capturing {time_str}...", end='', flush=True)
            
            filename = os.path.join(OUTPUT_DIR, f"frame_{frame_count:04d}.png")
            if os.path.exists(filename):
                print(" Skipped (exists).")
                frame_count += 1
                current_time += timedelta(hours=3)
                continue

            try:
                await page.goto(url)
                # Wait for the map to load. 
                # Ventusky usually loads the base map then the data layers.
                await page.wait_for_load_state("networkidle", timeout=60000)
                
                # Additional wait to ensure canvas render
                await page.wait_for_timeout(3000)
                
                # Remove cookie banner if present (best effort)
                try:
                    await page.evaluate("() => { const banner = document.querySelector('.cookie-banner'); if(banner) banner.remove(); }")
                except:
                    pass

                filename = os.path.join(OUTPUT_DIR, f"frame_{frame_count:04d}.png")
                await page.screenshot(path=filename)
                print(" Done.")
                frame_count += 1
            except Exception as e:
                print(f" Error: {e}")

            # Increment by 3 hours
            current_time += timedelta(hours=3)

        await browser.close()
        print("Capture complete.")

if __name__ == "__main__":
    asyncio.run(run())
