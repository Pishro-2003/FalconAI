import csv
import os
import time
from datetime import datetime, timezone

import requests

from app.market import get_market_price

CSV_FILE = "crypto_prices.csv"


def init_csv() -> None:
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Time", "BTC", "ETH"])


def save_to_csv(timestamp: str, btc: float, eth: float) -> None:
    with open(CSV_FILE, mode="a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([timestamp, btc, eth])


def start_collecting(interval: int = 30, retry_delay: int = 5) -> None:
    print("data logger active. collecting prices with full timestamp...")
    init_csv()

    while True:
        try:
            data = get_market_price()

            if data:
                now = datetime.now(timezone.utc).astimezone()
                timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

                btc_price = float(data.get("bitcoin", {}).get("usd", 0))
                eth_price = float(data.get("ethereum", {}).get("usd", 0))

                print(f"[{timestamp}] BTC: ${btc_price} | ETH: ${eth_price}")
                save_to_csv(timestamp, btc_price, eth_price)

                time.sleep(interval)
            else:
                print(f"خطا در دریافت قیمت. {retry_delay} ثانیه صبر...")
                time.sleep(retry_delay)

        except requests.RequestException as e:
            print(f"خطای شبکه یا API: {e}")
            time.sleep(retry_delay)


if __name__ == "__main__":
    start_collecting(30)