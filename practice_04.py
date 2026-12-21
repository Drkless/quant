r"""练习 04 | 把沪深 300 历史行情整理成可以研究的面板

运行 .\.venv\Scripts\python.exe practice_04.py
只改三个 TODO，每次完成一个就运行。先用小样本自检，再读取本地行情。
研究问题：过去 5 个交易日涨幅靠前的股票，接下来表现如何？
"""
from pathlib import Path

import pandas as pd


def close_panel(raw):
    """输入的索引为 (instrument, datetime)，价格列为 $close。
    输出行是日期、列是股票，两轴升序。保留缺失值，不能用 0 补价格。
    """
    # TODO 1 将股票代码从索引移到列。
    close = raw["$close"]
    panel = close.unstack("instrument")
    return panel.sort_index(axis = 0).sort_index(axis = 1)


def momentum(close, days):
    """计算从 t-days 收盘到 t 收盘的涨幅，放在 t 行。"""
    # TODO 2 两端任一价格缺失时保留 NaN。
    return close / close.shift(days) - 1


def forward_return(close):
    """t 收盘后打分，t+1 收盘买入，t+2 收盘卖出。收益记在 t 行。
    例如周二收盘 100，周三收盘 103，周一行应填 0.03。
    """
    # TODO 3 未来价格仅用于评价，最后两行应为空。
    buy = close.shift(-1)
    sell = close.shift(-2)
    return sell / buy - 1


def load_quotes():
    import qlib
    from qlib.data import D

    path = Path(__file__).resolve().parent / "qlib_data" / "cn_data"
    qlib.init(provider_uri=str(path), region="cn", kernels=1)
    raw = D.features(D.instruments("csi300"), ["$close"],
                     start_time="2019-01-01", end_time="2019-12-31", freq="day")
    return raw


def check(step, actual, expected):
    if actual is None:
        print(f"下一步请完成 TODO {step}，提示在文件末尾。")
        return False
    try:
        pd.testing.assert_frame_equal(actual, expected, check_names=False,
                                      check_dtype=False, check_exact=False)
    except AssertionError:
        print(f"TODO {step} 未通过。期望结果\n{expected}\n你的结果\n{actual}")
        return False
    print(f"TODO {step} 通过")
    return True


def main():
    dates = pd.date_range("2024-03-04", periods=5, freq="B", name="datetime")
    close = pd.DataFrame({"A": [80, 100, 110, 88, 132],
                          "B": [20, 10, None, 15, 12]}, index=dates)
    close.columns.name = "instrument"
    raw = close.stack().swaplevel().sort_index(ascending=False).to_frame("$close")
    print("小样本输入（前 5 行）\n", raw.head())
    print(raw["$close"])
    if not check(1, close_panel(raw), close):
        return
    past = pd.DataFrame({"A": [None, None, .375, -.12, .2],
                         "B": [None, None, None, .5, None]}, index=dates)
    if not check(2, momentum(close, 2), past):
        return
    future = pd.DataFrame({"A": [.1, -.2, .5, None, None],
                           "B": [None, None, -.2, None, None]}, index=dates)
    if not check(3, forward_return(close), future):
        return

    quotes = load_quotes()
    prices = close_panel(quotes)
    print(f"2019 年沪深 300 历史成分股共 {prices.shape[1]} 只，{len(prices)} 个交易日")
    print(prices.iloc[:7, :4])
    signal = momentum(prices, 5)
    label = forward_return(prices)
    # 先按当天可见的信号选股，再查看标签，不能提前剔除未来缺价的股票。
    day = prices.index[10]
    top = signal.loc[day].nlargest(5)
    print(f"观察 {day.date()} 的前五名（收益用小数表示）")
    print(pd.DataFrame({"过去5日涨幅": top, "随后1日收益": label.loc[day, top.index]}))
    print("思考：为什么全年出现过的股票可能超过 300 只？为什么单日的前五名不足以判断动量有效？")


if __name__ == "__main__":
    main()

# 提示 1 选出价格列后，尝试 unstack("instrument") 和 sort_index()。
# 提示 2 shift(2) 将两行前的价格放到当前行。收益率等于卖价除以买价再减 1。
# 提示 3 先分别写出买入价和卖出价。向未来取值时，shift 参数为负数。
