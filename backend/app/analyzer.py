from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "crypto_prices.csv"

def create_candles():
    df = pd.read_csv(CSV_FILE)
    
    df["Time"] = pd.to_datetime(df["Time"])
    df = df.sort_values("Time")
    df = df.set_index("Time")

    btc = df["BTC"].resample("1min").ohlc()

    eth = df["ETH"].resample("1min").ohlc()  
    
    btc = btc.dropna()
    eth = eth.dropna()
    
    btc.to_csv(BASE_DIR / "btc_candles_1m.csv")
    eth.to_csv(BASE_DIR / "eth_candles_1m.csv")
    
    print("\nBTC Candles:")
    print(btc.tail())
    
    print("\nETH Candles:")
    print(eth.tail())
    
    print("\n Candles created successfully!")
    
if __name__== "__main__":
    create_candles()      