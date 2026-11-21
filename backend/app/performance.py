from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "btc_candles_1m.csv"

INITIAL_BALANCE = 1000.0
FEE_RATE = 0.001  # 0.1%


def load_data():

    df = pd.read_csv(CSV_FILE)

    df["Time"] = pd.to_datetime(df["Time"])

    df = df.sort_values("Time").reset_index(drop=True)

    return df


def add_indicators(df):

    # EMA 20
    df["EMA_20"] = (
        df["close"]
        .ewm(span=20, adjust=False)
        .mean()
    )

    # RSI 14
    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    average_gain = gain.rolling(14).mean()
    average_loss = loss.rolling(14).mean()

    rs = average_gain / average_loss

    df["RSI_14"] = 100 - (100 / (1 + rs))

    # MACD
    ema_12 = df["close"].ewm(
        span=12,
        adjust=False
    ).mean()

    ema_26 = df["close"].ewm(
        span=26,
        adjust=False
    ).mean()

    df["MACD"] = ema_12 - ema_26

    df["MACD_Signal"] = df["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    return df


def create_signals(df):

    buy_condition = (
        (df["close"] > df["EMA_20"]) &
        (df["RSI_14"] > 50) &
        (df["MACD"] > df["MACD_Signal"])
    )

    sell_condition = (
        (df["close"] < df["EMA_20"]) &
        (df["RSI_14"] < 50) &
        (df["MACD"] < df["MACD_Signal"])
    )

    df["Signal"] = "HOLD"

    df.loc[buy_condition, "Signal"] = "BUY"
    df.loc[sell_condition, "Signal"] = "SELL"

    return df

def backtest(df):
    cash = INITIAL_BALANCE
    btc = 0.0

    trades = []
    equity_curve = []

    STOP_LOSS = 0.01
    TAKE_PROFIT = 0.01

    entry_price = None

    for i in range(1, len(df)):

        signal = df.loc[i - 1, "Signal"]
        open_price = df.loc[i, "open"]
        high_price = df.loc[i, "high"]
        low_price = df.loc[i, "low"]
        time = df.loc[i, "Time"]

        # BUY
        if signal == "BUY" and btc == 0:

            fee = cash * FEE_RATE
            amount_to_trade = cash - fee

            btc = amount_to_trade / open_price
            cash = 0

            entry_price = open_price

            trades.append({
                "time": time,
                "type": "BUY",
                "price": open_price
            })

        # STOP LOSS / TAKE PROFIT
        elif btc > 0:

            stop_price = entry_price * (1 - STOP_LOSS)
            take_price = entry_price * (1 + TAKE_PROFIT)

            # Stop Loss
            if low_price <= stop_price:

                value = btc * stop_price
                fee = value * FEE_RATE

                cash = value - fee
                btc = 0

                trades.append({
                    "time": time,
                    "type": "STOP_LOSS",
                    "price": stop_price
                })

                entry_price = None

            # Take Profit
            elif high_price >= take_price:

                value = btc * take_price
                fee = value * FEE_RATE

                cash = value - fee
                btc = 0

                trades.append({
                    "time": time,
                    "type": "TAKE_PROFIT",
                    "price": take_price
                })

                entry_price = None

            # SELL signal
            elif signal == "SELL":

                value = btc * open_price
                fee = value * FEE_RATE

                cash = value - fee
                btc = 0

                trades.append({
                    "time": time,
                    "type": "SELL",
                    "price": open_price
                })

                entry_price = None

        equity = cash + (btc * open_price)
        equity_curve.append(equity)

    final_price = df.iloc[-1]["close"]

    final_balance = cash + (btc * final_price)

    profit = final_balance - INITIAL_BALANCE

    return_percent = (
        profit / INITIAL_BALANCE
    ) * 100

    return (
        final_balance,
        profit,
        return_percent,
        trades,
        equity_curve
    )
def calculate_statistics(
    final_balance,
    profit,
    return_percent,
    trades,
    equity_curve
):
    wins = 0
    losses = 0
    stop_losses = 0
    take_profits = 0

    completed_trades = 0

    buy_price = None

    for trade in trades:
        trade_type = trade["type"]

        if trade_type == "BUY":
            buy_price = trade["price"]

        elif trade_type == "SELL":
            if buy_price is not None:
                completed_trades += 1

                if trade["price"] > buy_price:
                    wins += 1
                else:
                    losses += 1

                buy_price = None

        elif trade_type == "STOP_LOSS":
            stop_losses += 1

            if buy_price is not None:
                completed_trades += 1
                losses += 1
                buy_price = None

        elif trade_type == "TAKE_PROFIT":
            take_profits += 1

            if buy_price is not None:
                completed_trades += 1
                wins += 1
                buy_price = None

    if completed_trades > 0:
        win_rate = (wins / completed_trades) * 100
    else:
        win_rate = 0

    if equity_curve:
        equity = pd.Series(equity_curve)
        peak = equity.cummax()

        drawdown = (equity - peak) / peak
        max_drawdown = drawdown.min() * 100
    else:
        max_drawdown = 0

    print("\n" + "=" * 45)
    print(" " * 12 + "FALCON AI PERFORMANCE")
    print("=" * 45)

    print(f"Initial Balance : ${INITIAL_BALANCE:.2f}")
    print(f"Final Balance   : ${final_balance:.2f}")
    print(f"Profit / Loss   : ${profit:.2f}")
    print(f"Return          : {return_percent:.2f}%")

    print("-" * 45)

    print(f"Total Trades    : {len(trades)}")
    print(f"Completed       : {completed_trades}")
    print(f"Wins            : {wins}")
    print(f"Losses          : {losses}")
    print(f"Win Rate        : {win_rate:.2f}%")

    print("-" * 45)

    print(f"Stop Loss       : {stop_losses}")
    print(f"Take Profit     : {take_profits}")

    print("-" * 45)

    print(f"Max Drawdown    : {max_drawdown:.2f}%")
    print("\nLAST 10 TRADES")
    print("_" * 60)
    
    for trade in trades[-10:]:
        print(
            f"{trade['time']} | "
            f"{trade['type']:12} | "
            f"${trade['price']:.2f}"
        )
    print("=" * 45)
    
def main():

    df = load_data()

    df = add_indicators(df)

    df = create_signals(df)

    print("\n" + "=" * 40)
    print("LAST SIGNALS")
    print("=" * 40)

    print(
        df[
            [
                "Time",
                "close",
                "EMA_20",
                "RSI_14",
                "MACD",
                "MACD_Signal",
                "Signal"
            ]
        ].tail(10).to_string(index=False)
    )


if __name__ == "__main__":
    main()