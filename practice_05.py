r"""项目一 | 沪深 300 选股 · 05 动量还是反转？

运行 .\.venv\Scripts\python.exe practice_05.py
每次填一个 TODO，先过小样本，再用 2019 年行情做研究。
沿用练习 04 的时间线，t 收盘打分，t+1 收盘买入，t+2 收盘卖出。
后续 06 检查成本和样本外表现，07 与多因子模型比较。
"""
import pandas as pd

from practice_04 import close_panel, forward_return, load_quotes, momentum
import numpy as np

def daily_rank_ic(signal, label):
    """每天比较两份股票排名，返回以日期为索引的 Series。

    只在两边都有值的股票中分别排名，并列取平均名次。
    算两份排名的相关系数。排名无变化或有效股票不足两只时保留 NaN。
    """

    valid = signal.notna() & label.notna()
    signal_rank = signal.where(valid).rank(axis=1)
    label_rank = label.where(valid).rank(axis=1)
    ic = signal_rank.corrwith(label_rank, axis=1)
    # TODO 1 用 valid 筛选两张表，按行排名，再按行求相关。
    return ic


def assign_groups(signal):
    """返回同形状的分组表。每天从弱到强分为 G1 到 G5，填数字 1 到 5。

    按当天信号的百分位排名分组，区间为 (0, 20%]、(20%, 40%] 等。
    同分按原列顺序打破平局，缺失信号保留 NaN。分组时不能看未来收益。
    """
    # TODO 2 把百分位排名乘以 5，再向上取整。

    rank_ret = np.ceil(signal.rank(axis = 1, pct = True, method = "first").mul(5))
    return rank_ret


def check_examples():
    signal = pd.DataFrame([[1, 2, 3, 4, 5, None],
                           [5, 4, 3, 2, 1, 1],
                           [2, 2, 2, 2, 2, None]], columns=list("ABCDEF"))
    label = pd.DataFrame([[1, None, 3, 2, 4, 99],
                          [1, 2, 3, 4, 5, 5],
                          [1, 2, 3, 4, 5, 6]], columns=signal.columns)
    ic = daily_rank_ic(signal, label)
    if ic is None:
        print("从 TODO 1 开始。第一行只比较 A、C、D、E，预期相关系数为 0.8。")
        return False
    pd.testing.assert_series_equal(ic, pd.Series([.8, -1., float("nan")]),
                                   check_names=False, check_dtype=False)
    print("TODO 1 通过")
    groups = assign_groups(signal)
    if groups is None:
        print("接着写 TODO 2。第一行 B 的未来收益缺失，但它仍属于 G2。")
        return False
    expected = pd.DataFrame([[1, 2, 3, 4, 5, None],
                             [5, 5, 4, 3, 1, 2],
                             [1, 2, 3, 4, 5, None]], columns=signal.columns)
    pd.testing.assert_frame_equal(groups, expected, check_dtype=False)
    print("TODO 2 通过")
    return True


def main():
    if not check_examples():
        return
    prices = close_panel(load_quotes())
    signal = momentum(prices, 5)
    groups = assign_groups(signal)
    label = forward_return(prices)
    ic = daily_rank_ic(signal, label).dropna()
    print(f"2019 年有效天数 {len(ic)}，平均 Rank IC {ic.mean():.4f}，"
          f"正值占比 {(ic > 0).mean():.2%}")

    # 先算每天组内等权平均，再让每个交易日权重相同。
    # 仅统计有收益记录的股票，单独展示缺失数量，避免把缺失当成零收益。
    daily = {}
    for i in range(1, 6):
        members = groups.eq(i)
        returns = label.where(members)
        daily[f"G{i}"] = returns.mean(axis=1)
        missing = (members & label.isna()).iloc[:-2].sum().sum()
        print(f"G{i} 缺失收益 {missing} 股次（不含期末两天）")
    daily = pd.DataFrame(daily).dropna()
    print(f"五组都有数据的 {len(daily)} 天，日均收益（未扣成本）")
    print(daily.mean().map("{:.4%}".format).to_string())
    print(f"G5 − G1 日均收益差 {(daily.G5 - daily.G1).mean():.4%}")
    print("从 G1 到 G5，收益是否逐组上升？两端的差值和平均 Rank IC 同方向吗？")


if __name__ == "__main__":
    main()

# 提示 1 试试 where(valid)、rank(axis=1) 和 corrwith(..., axis=1)。
# 提示 2 rank 的 pct=True 返回百分位，method="first" 按出现顺序处理并列。
# 可以在文件开头 import numpy as np，再用 np.ceil 向上取整。
