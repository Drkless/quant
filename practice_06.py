r"""练习 06 | 买入 G1，扣完手续费还剩多少？

运行练习  .\.venv\Scripts\python.exe -X utf8 practice_06.py
直接演示  .\.venv\Scripts\python.exe -X utf8 practice_06.py --demo

每次把一个 return None 换成你的计算代码，再运行练习。
沿用 05 的决定，按过去 5 日涨幅分组，买最弱的 G1。
先研究 2019，再固定规则看 2020 已有数据。基准为同一股票池等权组合。
"""
import argparse
from pathlib import Path

import pandas as pd

from practice_04 import close_panel, forward_return, momentum
from practice_05 import assign_groups


def target_weights(groups):
    print(groups.head())
    """输入日期 × 股票的分组表，返回同形状的目标权重表。
    每天只买 G1，资金平分。两只各 0.5，其他股票为 0。
    没有 G1 时全部为 0。只能使用当天分组。
    """
    # TODO 1 用 groups.eq(1) 找出成员，按行数人数，再按行相除。
    return None


def turnover(weights):
    """返回每日单边换手率 Series，第一天从现金建仓，满仓记 1。
    昨天 ABCDE，今天 ABEFG，每只 20%，换手率就是 0.4。
    把现金也当成一列，现金权重 = 1 - 当天股票权重之和。
    """
    # TODO 2 股票权重变化绝对值之和，加上现金变化绝对值，再除以 2。
    # 提示：前一天股票权重用 shift(1, fill_value=0)，现金初值为 1。
    return None


def net_return(gross, bought, sold, fee=0.001):
    """输入毛收益率、买入比例、卖出比例三个 Series，返回净收益率 Series。
    fee 是单边费率。买卖各 40% 时，两边分别扣费。首次建仓只扣买入费。
    """
    # TODO 3 从 gross 中扣除买入和卖出手续费。比例均用小数。
    return None


def check_examples(make_weights, calc_turnover, calc_net):
    groups = pd.DataFrame([[1, 1, 1, 1, 1, 2, None],
                           [1, 1, 2, 2, 1, 1, 1],
                           [1, 1, 2, 2, 1, 1, 1],
                           [2, 2, 2, 2, 2, 2, 2]], columns=list("ABCDEFG"))
    expected = pd.DataFrame([[.2, .2, .2, .2, .2, 0, 0],
                             [.2, .2, 0, 0, .2, .2, .2],
                             [.2, .2, 0, 0, .2, .2, .2],
                             [0] * 7], columns=groups.columns)
    weights = make_weights(groups)
    if weights is None:
        print("先做 TODO 1。第一天 A 到 E 各占 20%，F 和 G 都是 0。")
        return False
    pd.testing.assert_frame_equal(weights, expected, check_dtype=False)
    print("第 1 步通过")
    rate = calc_turnover(weights)
    if rate is None:
        print("接着做 TODO 2。建仓、换两只、保持不变、清仓分别是多少？")
        return False
    pd.testing.assert_series_equal(rate, pd.Series([1., .4, 0., 1.]), check_names=False)
    print("第 2 步通过")
    gross = pd.Series([0., .001681, .001681, 0.])
    net = calc_net(gross, pd.Series([1., .4, 0., 0.]), pd.Series([0., .4, 0., 1.]))
    if net is None:
        print("最后做 TODO 3。第二天本金 100 万，毛收益 1681 元，净收益应为 881 元。")
        return False
    pd.testing.assert_series_equal(net, pd.Series([-.001, .000881, .001681, -.001]),
                                   check_names=False)
    print(f"第 3 步通过。第二天净收益 {net.iloc[1] * 1_000_000:.0f} 元。")
    return True


def evaluate(weights, label, calc_turnover, calc_net):
    # t 行目标在 t+1 收盘成交，赚取 t+1 到 t+2 的收益。
    # 用目标权重变化近似交易量，忽略价格造成的权重漂移。
    # 缺失收益的仓位贡献按 0 估算，保留原权重并披露缺失股次。
    missing = (weights.gt(0) & label.isna()).sum().sum()
    gross = (weights * label.fillna(0)).sum(axis=1)
    rate = calc_turnover(weights)
    # 买入 - 卖出 = 股票总仓位变化，单边换手率 = 买卖比例中较大的一方。
    exposure = weights.sum(axis=1)
    change = exposure - exposure.shift(1, fill_value=0)
    bought = rate + change.clip(upper=0)
    sold = rate - change.clip(lower=0)
    net = calc_net(gross, bought, sold)
    return {"日均毛收益": gross.mean(), "日均换手": rate.mean(),
            "日均费用": (gross - net).mean(), "日均净收益": net.mean(),
            "累计净收益": (1 + net).prod() - 1, "缺失股次": int(missing)}


def research(make_weights, calc_turnover, calc_net):
    import qlib
    from qlib.data import D

    path = Path(__file__).resolve().parent / "qlib_data" / "cn_data"
    qlib.init(provider_uri=str(path), region="cn", kernels=1)
    raw = D.features(D.instruments("csi300"), ["$close"], start_time="2019-01-01",
                     end_time="2020-09-25", freq="day")
    prices = close_panel(raw)
    print("买卖各收千分之一。每段独立建仓，期末按市值计价，不额外清仓。")
    print("缺失收益按零估算，忽略滑点、其他税费及成交限制。")
    for year, title in [("2019", "研究期"), ("2020", "样本外")]:
        # 每段单独预热 5 天，去掉末尾两天，确保收益不跨年。
        close = prices.loc[year]
        signal = momentum(close, 5).iloc[5:-2]
        label = forward_return(close).loc[signal.index]
        strategy = make_weights(assign_groups(signal))
        eligible = signal.notna()
        benchmark = eligible.div(eligible.sum(axis=1).clip(lower=1), axis=0)
        print(f"\n{title} {year}，行情截至 {close.index[-1].date()}，共 {len(signal)} 个信号日")
        for name, weights in [("G1", strategy), ("等权基准", benchmark)]:
            stats = evaluate(weights, label, calc_turnover, calc_net)
            missing = stats.pop("缺失股次")
            print(name, *(f"{key} {value:.4%}" for key, value in stats.items()),
                  f"缺失 {missing} 股次")
    print("\n想一想，G1 扣费后还赚钱吗？和同期等权基准相比呢？")


# 以下是演示用参考答案。自己练习时可以先折叠这个函数。
def demo_functions():
    def weights(groups):
        members = groups.eq(1)
        return members.div(members.sum(axis=1).clip(lower=1), axis=0)

    def rate(w):
        delta = w - w.shift(1, fill_value=0)
        cash_delta = -delta.sum(axis=1)
        return (delta.abs().sum(axis=1) + cash_delta.abs()) / 2

    def net(gross, bought, sold, fee=0.001):
        return gross - (bought + sold) * fee

    return weights, rate, net


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="练习 06")
    parser.add_argument("--demo", action="store_true", help="用参考答案运行")
    args = parser.parse_args()
    functions = demo_functions() if args.demo else (target_weights, turnover, net_return)
    if check_examples(*functions):
        research(*functions)
