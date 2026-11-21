from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "btc_candles_1m.csv"


def calculate_indicators():
    df = pd.read_csv(CSV_FILE)
    df["Time"] = pd.to_datetime(df["Time"])
    df = df.sort_values("Time")
    df["EMA_20"] =( df["close"].ewm(span=20, adjust=False).mean() )
    
    delta = df["close"].diff()
    
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    
    average_gain = gain.rolling(14).mean()
    average_loss = loss.rolling(14).mean()
    
    rs = average_gain / average_loss
    
    df["RSI_14"] = 100 - (100 / (1 + rs))
    
    ema_12 = df["close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["close"].ewm(span=26, adjust=False).mean()
    
    df["MACD"] = ema_12 - ema_26
    
    df["MACD_Signal"] = (
        df["MACD"]
        .ewm(span=9, adjust=False)
        .mean()
    )
    print("\nBTC Indicators:")
    print(df[["Time", "close", "EMA_20", "RSI_14", "MACD", "MACD_Signal"]].tail(10))
    
if __name__ == "__main__":
    calculate_indicators()     