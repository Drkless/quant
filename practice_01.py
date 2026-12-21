r"""练习 01：GOOG 出现金叉后，接下来 5 个交易日表现如何？

在项目根目录运行 .\.venv\Scripts\python.exe practice_01.py
只修改下面三个函数，每填好一个就运行一次。卡住时再看文件末尾的提示。
"""
from math import isclose

import pandas as pd
from backtesting.test import GOOG


def moving_average(close, days):
    """返回每一天最近 days 个收盘价的均值。天数不足时保留 NaN。"""
    # TODO 1：例如 [10, 12, 14] 的两日均线是 [NaN, 11, 13]。
    return close.rolling(window=days).mean()



def golden_cross(fast, slow):
    """昨天快线严格低于慢线，今天严格高于慢线，才标为 True。"""
    # TODO 2：返回和 fast 等长的布尔序列。相等或缺少数据都不算。
    y_fast = fast.shift(1)
    y_slow = slow.shift(1)
    return (y_fast < y_slow) & (fast > slow)



def forward_return(prices, days):
    """在信号日这一行记录从次日开盘到第 days 个交易日收盘的收益率。"""
    # TODO 3：如周一收盘发信号，days=2，周二开盘 100，周三收盘 103，
    # 则周一这一行填 0.03。忽略费用，缺少未来价格时保留 NaN。
    buy_price = prices["Open"].shift(-1)
    sold_price = prices["Close"].shift(-days)
    return (sold_price - buy_price) / buy_price


def check(result, expected, step, hint):
    if result is None:
        print(f"下一步：完成 TODO {step}。{hint}")
        return False
    try:
        pd.testing.assert_series_equal(result, expected, check_names=False,
                                       check_dtype=False, check_exact=False)
    except AssertionError as error:
        print(f"第 {step} 步再检查一下。{hint}\n{error}")
        return False
    print(f"第 {step} 步小样本通过。")
    return True


def main():
    print(GOOG.head())
    if not check(moving_average(pd.Series([10, 12, 14]), 2),
                 pd.Series([float("nan"), 11, 13]), 1, "窗口长度由 days 决定。"):
        return
    fast = pd.Series([3, 1, 3, 4, 2, 3])
    if not check(golden_cross(fast, pd.Series([2] * 6)),
                 pd.Series([False, False, True, False, False, False]), 2,
                 "连续高于慢线的第二天不算金叉。"):
        return
    sample = pd.DataFrame({"Open": [80, 100, 110, 99], "Close": [90, 105, 103, 99]})
    if not check(forward_return(sample, 2),
                 pd.Series([0.03, -0.10, float("nan"), float("nan")]), 3,
                 "收益率等于卖价除以买价再减 1。"):
        return

    fast = moving_average(GOOG.Close, 10)
    slow = moving_average(GOOG.Close, 20)
    signal = golden_cross(fast, slow)
    returns = forward_return(GOOG, 5)
    eligible = slow.notna() & slow.shift(1).notna() & returns.notna()
    events = returns[eligible & signal]
    baseline = returns[eligible]
    if not (len(events) == 47 and isclose(events.mean(), 0.013397, abs_tol=1e-6)
            and isclose(baseline.mean(), 0.004208, abs_tol=1e-6)):
        print("真实数据未通过。检查是否用了传入的窗口长度，是否保留日期索引。")
        return
    print("GOOG 核对通过。下表统计每个观察窗口的毛收益，未扣费用。")
    for name, series in [("金叉日", events), ("全部可比日（含金叉）", baseline)]:
        print(f"{name}：{len(series)} 次，均值 {series.mean():.2%}，"
              f"中位数 {series.median():.2%}，正收益比例 {(series > 0).mean():.2%}")
    print("请手算核对第一次金叉：", events.index[0].date())
    print(GOOG.loc[events.index[0]:, ["Open", "Close"]].head(6))
    print("思考：观察窗口可能重叠，为什么不能把这些收益直接连乘成账户净值？")


if __name__ == "__main__":
    main()

# 提示 1：试试 Series.rolling(窗口长度).mean()。
# 提示 2：shift(1) 把昨天的值放在今天。用 & 连接两个带括号的条件。
# 提示 3：shift(-n) 把未来第 n 行对齐到今天。它只能用于事后评价，
#         不能出现在决定是否买入的信号中。
