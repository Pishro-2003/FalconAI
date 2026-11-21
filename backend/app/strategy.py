from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = BASE_DIR / "btc_candles_1m.csv"


def load_data():
    print("Loading market data...")

    df = pd.read_csv(CSV_FILE)

    df["Time"] = pd.to_datetime(df["Time"])
    df = df.sort_values("Time")
    df = df.reset_index(drop=True)

    print(f"Loaded {len(df)} candles.")

    return df


def add_indicators(df):
    df = df.copy()

    # EMA 20
    df["EMA_20"] = df["close"].ewm(
        span=20,
        adjust=False
    ).mean()

    # RSI 14
    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()

    rs = avg_gain / avg_loss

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
    df = df.copy()

    df["Signal"] = "HOLD"

    buy_condition = (
        (df["close"] > df["EMA_20"])
        & (df["RSI_14"] > 50)
        & (df["MACD"] > df["MACD_Signal"])
    )

    sell_condition = (
        (df["close"] < df["EMA_20"])
        & (df["RSI_14"] < 50)
        & (df["MACD"] < df["MACD_Signal"])
    )

    previous_buy = buy_condition.shift(
        1, fill_value=False
    )

    previous_sell = sell_condition.shift(
        1, fill_value=False
    )

    new_buy = buy_condition & ~previous_buy
    new_sell = sell_condition & ~previous_sell

    df.loc[new_buy, "Signal"] = "BUY"
    df.loc[new_sell, "Signal"] = "SELL"

    return df


def analyze_conditions(df):

    buy_ema = df["close"] > df["EMA_20"]
    buy_rsi = df["RSI_14"] > 50
    buy_macd = df["MACD"] > df["MACD_Signal"]

    sell_ema = df["close"] < df["EMA_20"]
    sell_rsi = df["RSI_14"] < 50
    sell_macd = df["MACD"] < df["MACD_Signal"]

    print("\n" + "=" * 40)
    print("CONDITION ANALYSIS")
    print("=" * 40)

    print("\nBUY CONDITIONS")
    print(f"EMA  : {buy_ema.sum()}")
    print(f"RSI  : {buy_rsi.sum()}")
    print(f"MACD : {buy_macd.sum()}")
    print(f"ALL  : {(buy_ema & buy_rsi & buy_macd).sum()}")

    print("\nSELL CONDITIONS")
    print(f"EMA  : {sell_ema.sum()}")
    print(f"RSI  : {sell_rsi.sum()}")
    print(f"MACD : {sell_macd.sum()}")
    print(f"ALL  : {(sell_ema & sell_rsi & sell_macd).sum()}")

    print("=" * 40)


def backtest(
    df,
    initial_balance=1000,
    stop_loss_percent=0.005,
    take_profit_percent=0.01,
    fee_rate=0.001,
    slippage_rate=0.0005
):

    balance = initial_balance
    btc_amount = 0.0

    entry_price = 0.0
    stop_price = 0.0
    take_price = 0.0

    trades = []

    total_buy_fees = 0.0
    total_sell_fees = 0.0
    total_slippage = 0.0

    def buy_position(price, current_balance):

        nonlocal total_buy_fees
        nonlocal total_slippage

        execution_price = price * (1 + slippage_rate)

        fee = current_balance * fee_rate

        amount = (
            current_balance - fee
        ) / execution_price

        buy_slippage = amount * (
            execution_price - price
        )

        total_buy_fees += fee
        total_slippage += buy_slippage

        return amount, execution_price

    def sell_position(amount, price):

        nonlocal total_sell_fees
        nonlocal total_slippage

        execution_price = price * (1 - slippage_rate)

        gross_value = amount * execution_price

        fee = gross_value * fee_rate

        sell_slippage = amount * (
            price - execution_price
        )

        total_sell_fees += fee
        total_slippage += sell_slippage

        return gross_value - fee, execution_price

    for i in range(1, len(df)):

        signal = df.loc[i - 1, "Signal"]

        open_price = df.loc[i, "open"]
        high_price = df.loc[i, "high"]
        low_price = df.loc[i, "low"]

        current_time = df.loc[i, "Time"]

        if btc_amount > 0:

            # Stop Loss
            if low_price <= stop_price:

                exit_price = min(
                    open_price,
                    stop_price
                )

                balance, execution_price = sell_position(
                    btc_amount,
                    exit_price
                )

                trades.append({
                    "type": "STOP_LOSS",
                    "price": execution_price,
                    "time": current_time
                })

                btc_amount = 0.0
                entry_price = 0.0
                stop_price = 0.0
                take_price = 0.0

                continue

            # Take Profit
            if high_price >= take_price:

                exit_price = max(
                    open_price,
                    take_price
                )

                balance, execution_price = sell_position(
                    btc_amount,
                    exit_price
                )

                trades.append({
                    "type": "TAKE_PROFIT",
                    "price": execution_price,
                    "time": current_time
                })

                btc_amount = 0.0
                entry_price = 0.0
                stop_price = 0.0
                take_price = 0.0

                continue

            # Sell Signal
            if signal == "SELL":

                balance, execution_price = sell_position(
                    btc_amount,
                    open_price
                )

                trades.append({
                    "type": "SELL",
                    "price": execution_price,
                    "time": current_time
                })

                btc_amount = 0.0
                entry_price = 0.0
                stop_price = 0.0
                take_price = 0.0

                continue

        # Buy Signal
        if btc_amount == 0 and signal == "BUY" and balance > 0:

            btc_amount, entry_price = buy_position(
                open_price,
                balance
            )

            stop_price = entry_price * (
                1 - stop_loss_percent
            )

            take_price = entry_price * (
                1 + take_profit_percent
            )

            balance = 0.0

            trades.append({
                "type": "BUY",
                "price": entry_price,
                "time": current_time
            })

    # Close remaining position
    if btc_amount > 0:

        final_price = df.iloc[-1]["close"]

        balance, execution_price = sell_position(
            btc_amount,
            final_price
        )

        trades.append({
            "type": "FINAL_CLOSE",
            "price": execution_price,
            "time": df.iloc[-1]["Time"]
        })

    profit = balance - initial_balance

    return_percent = (
        profit / initial_balance
    ) * 100

    total_fees = (
        total_buy_fees + total_sell_fees
    )

    return {
        "initial_balance": initial_balance,
        "final_balance": balance,
        "profit": profit,
        "return_percent": return_percent,
        "total_buy_fees": total_buy_fees,
        "total_sell_fees": total_sell_fees,
        "total_fees": total_fees,
        "total_slippage": total_slippage,
        "total_trades": len(trades),
        "trades": trades
    }


def print_results(result):

    print("\n" + "=" * 45)
    print("FALCON AI BACKTEST")
    print("=" * 45)

    print(
        f"Initial balance : "
        f"${result['initial_balance']:.2f}"
    )

    print(
        f"Final balance   : "
        f"${result['final_balance']:.2f}"
    )

    print(
        f"Profit / Loss   : "
        f"${result['profit']:.2f}"
    )

    print(
        f"Return          : "
        f"{result['return_percent']:.2f}%"
    )

    print("\nTRANSACTION COSTS")

    print(
        f"Buy fees        : "
        f"${result['total_buy_fees']:.4f}"
    )

    print(
        f"Sell fees       : "
        f"${result['total_sell_fees']:.4f}"
    )

    print(
        f"Total fees      : "
        f"${result['total_fees']:.4f}"
    )

    print(
        f"Total slippage  : "
        f"${result['total_slippage']:.4f}"
    )

    print(
        f"Total costs     : "
        f"${result['total_fees'] + result['total_slippage']:.4f}"
    )

    print(
        f"Trades          : "
        f"{result['total_trades']}"
    )

    if result["trades"]:

        print("\nTrades:")

        for trade in result["trades"]:

            print(
                f"{trade['time']} | "
                f"{trade['type']:12} | "
                f"${trade['price']:.2f}"
            )


def main():

    df = load_data()

    df = add_indicators(df)

    df = create_signals(df)

    df = df.dropna().reset_index(drop=True)

    analyze_conditions(df)

    result = backtest(df)

    print("\n" + "=" * 40)
    print("TRADE SUMMARY")
    print("=" * 40)

    trades = result["trades"]

    completed_trades = []

    current_entry = None

    for trade in trades:

        if trade["type"] == "BUY":

            current_entry = trade

        elif current_entry is not None:

            entry_price = current_entry["price"]
            exit_price = trade["price"]

            pnl_percent = (
                (exit_price - entry_price)
                / entry_price
            ) * 100

            completed_trades.append(pnl_percent)

            current_entry = None

    if completed_trades:

        wins = [
            x for x in completed_trades
            if x > 0
        ]

        losses = [
            x for x in completed_trades
            if x <= 0
        ]

        print(
            f"Completed trades : "
            f"{len(completed_trades)}"
        )

        print(f"Wins             : {len(wins)}")
        print(f"Losses           : {len(losses)}")

        print(
            f"Average trade    : "
            f"{sum(completed_trades) / len(completed_trades):.4f}%"
        )

        if wins:

            print(
                f"Average win      : "
                f"{sum(wins) / len(wins):.4f}%"
            )

        if losses:

            print(
                f"Average loss     : "
                f"{sum(losses) / len(losses):.4f}%"
            )

    print_results(result)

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