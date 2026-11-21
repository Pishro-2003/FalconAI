import time

import pandas as pd
import requests

URL = "https://data-api.binance.vision/api/v3/klines"

SYMBOL = "BTCUSDT"
INTERVAL = "1m"
LIMIT = 1000
TOTAL_CANDLES = 5000

all_data = []
end_time = None

while len(all_data) < TOTAL_CANDLES:
    params = {
        "symbol": SYMBOL,
        "interval": INTERVAL,
        "limit": LIMIT
    }

    if end_time is not None:
        params["endTime"] = end_time

    response = requests.get(URL, params=params, timeout=20)
    response.raise_for_status()

    data = response.json()

    if not data:
        break

    all_data = data + all_data
    end_time = data[0][0] - 1

    print(f"Downloaded: {len(all_data)} candles")

    time.sleep(0.2)

all_data = all_data[-TOTAL_CANDLES:]

df = pd.DataFrame(
    all_data,
    columns=[
        "Time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_volume",
        "trades",
        "taker_buy_volume",
        "taker_buy_quote_volume",
        "ignore"
    ]
)

df = df[
    ["Time", "open", "high", "low", "close", "volume"]
]

df["Time"] = pd.to_datetime(df["Time"], unit="ms")

for column in ["open", "high", "low", "close", "volume"]:
    df[column] = pd.to_numeric(df[column])

output_file = "btc_candles_1m.csv"

df.to_csv(output_file, index=False)

print("\nHistorical data saved successfully!")
print(f"Total candles: {len(df)}")
print(f"File: {output_file}")
print(df.tail())