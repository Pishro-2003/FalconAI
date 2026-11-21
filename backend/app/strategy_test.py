from strategy import load_data, add_indicators, backtest


def create_macd_strategy(df):
    df = df.copy()
    df["Signal"] = "HOLD"

    macd_bull = df["MACD"] > df["MACD_Signal"]
    macd_bear = df["MACD"] < df["MACD_Signal"]

    previous_buy = macd_bull.shift(1, fill_value=False)
    previous_sell = macd_bear.shift(1, fill_value=False)

    new_buy = macd_bull & ~previous_buy
    new_sell = macd_bear & ~previous_sell

    df.loc[new_buy, "Signal"] = "BUY"
    df.loc[new_sell, "Signal"] = "SELL"

    return df


def main():
    df = load_data()
    df = add_indicators(df)
    df = df.dropna().reset_index(drop=True)

    total = len(df)
    section_size = total // 5

    settings = [
        (0.005, 0.01),
        (0.01, 0.01),
        (0.02, 0.03),
    ]

    print("\n" + "=" * 100)
    print("FALCON AI MACD SL/TP STABILITY TEST")
    print("=" * 100)

    for sl, tp in settings:
        positive_no_costs = 0
        positive_with_costs = 0

        total_profit_no_costs = 0
        total_profit_with_costs = 0

        print(f"\nSL = {sl * 100:.1f}% | TP = {tp * 100:.1f}%")
        print("-" * 100)

        for i in range(5):
            start = i * section_size

            if i == 4:
                end = total
            else:
                end = (i + 1) * section_size

            test_df = df.iloc[start:end].copy()
            test_df = test_df.reset_index(drop=True)

            test_df = create_macd_strategy(test_df)

            
            result_no_costs = backtest(
                test_df,
                stop_loss_percent=sl,
                take_profit_percent=tp,
                fee_rate=0,
                slippage_rate=0
            )

            result_fees_only = backtest(
                test_df,
                stop_loss_percent=sl,
                take_profit_percent=tp,
                fee_rate=0.001,
                slippage_rate=0
            )

            result_with_costs = backtest(
                test_df,
                stop_loss_percent=sl,
                take_profit_percent=tp,
                fee_rate=0.001,
                slippage_rate=0.0005
            )

            profit_no_costs = result_no_costs["profit"]
            profit_fees_only = result_fees_only["profit"]
            profit_with_costs = result_with_costs["profit"]

            print(
                f"SECTION {i + 1}: "
                f"No costs: ${profit_no_costs:>8.2f} | "
                f"Fees only: ${profit_fees_only:>8.2f} | "
                f"Fees + slippage: ${profit_with_costs:>8.2f}"
            )

            profit_no_costs = result_no_costs["profit"]
            profit_with_costs = result_with_costs["profit"]

            difference = profit_with_costs - profit_no_costs

            total_profit_no_costs += profit_no_costs
            total_profit_with_costs += profit_with_costs

            if profit_no_costs > 0:
                positive_no_costs += 1

            if profit_with_costs > 0:
                positive_with_costs += 1

        

        print("-" * 100)
        print(
            f"Positive sections without costs: "
            f"{positive_no_costs}/5"
        )
        print(
            f"Positive sections with costs: "
            f"{positive_with_costs}/5"
        )
        print(
            f"Total P/L without costs: "
            f"${total_profit_no_costs:.2f}"
        )
        print(
            f"Total P/L with costs: "
            f"${total_profit_with_costs:.2f}"
        )

    print("\n" + "=" * 100)


if __name__ == "__main__":
    main()