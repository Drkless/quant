r"""练习 06 | 买入 G1，扣完手续费还剩多少？

运行练习  .\.venv\Scripts\python.exe -X utf8 practice_06.py
直接演示  .\.venv\Scripts\python.exe -X utf8 practice_06.py --demo

假设你有 100 万元，每天都想把钱平均投给过去 5 个交易日涨幅最低的那组股票。
每天名单可能变化，买入和卖出都要交手续费。扣完费用，这个策略还赚钱吗？

练习 05 的 assign_groups 已经负责分组。它每天把有数据的股票按过去 5 日
涨幅从低到高分成五组。G 是 Group（组）的缩写，G1 最弱，G5 最强。
例如有 100 只有效股票时，涨幅排名最低的 20 只属于 G1。

你只需要完成三个函数。每做完一步，就替换对应的 return None 并运行练习。
  1. target_weights  根据分组，决定每只股票应该占总资金的多少。
  2. turnover        比较相邻两天的持仓，算出有多少资金需要换仓。
  3. net_return      从当天的毛收益率中扣掉买卖手续费。

程序先用下面的四天小例子检查答案。全部通过后，再用沪深 300 成分股数据回测。
回测中，当天收盘后确定名单，下一个交易日收盘调仓，再持有一个交易日。
先看 2019 年，再用同样的规则看 2020 年已有数据，并与所有有效股票等权持有的结果比较。
"""
import argparse
from pathlib import Path

import pandas as pd

from practice_04 import close_panel, forward_return, momentum
from practice_05 import assign_groups


def target_weights(groups):
    """第 1 步：看当天的分组表，决定每只股票分多少钱。

    输入 groups 是一张 pandas DataFrame。每行代表一天，每列代表一只股票。
    格子里的数字是组号，1 代表 G1，2 代表 G2，依此类推。NaN 表示未分组。
    运行时打印的是下面这张输入表。小例子直接指定组号，只测试如何分配资金。

                 A  B  C  D  E  F    G
    第一天       1  1  1  1  1  2  NaN
    第二天       1  1  2  2  1  1    1
    第三天       1  1  2  2  1  1    1
    第四天       2  2  2  2  2  2    2

    返回一张行列标签和顺序都不变的 DataFrame，把组号换成目标权重。
    权重表示一只股票占总资金的比例。第一天 A 到 E 都是 G1，平分 100 万元，
    每只分到 20 万元，所以 A 的输入是组号 1，输出是权重 0.2（20%）。

                 A    B    C    D    E    F    G
    第一天     0.2  0.2  0.2  0.2  0.2    0    0
    第二天     0.2  0.2    0    0  0.2  0.2  0.2
    第三天     0.2  0.2    0    0  0.2  0.2  0.2
    第四天       0    0    0    0    0    0    0

    每行只看当天的组号。有几只 G1 就平分成几份，其他股票和未分组股票都填 0。
    如果当天没有 G1，就全部持有现金，股票权重整行填 0，不要留下 NaN。
    """
    # print(groups.head())
    # TODO 1 用 groups.eq(1) 标记 G1，用 sum(axis=1) 统计每天有几只。
    # 提示：用 div(..., axis=0) 按日期对齐除数，注意处理数量为 0 的行。
    mask = groups.eq(1)
    count = mask.sum(axis = 1)
    weights = mask.div(count, axis = 0).fillna(0)
    return weights


def turnover(weights):
    """第 2 步：从昨天的持仓调到今天的目标，需要换掉多少资金？

    输入 weights 是第 1 步返回的权重表。返回按原日期索引排列的 pandas Series，
    每天一个单边换手率。本题取买入比例和卖出比例中较大的那个，忽略股价波动。

    第一天从全现金变成满仓，买入 100%，换手率为 1。
    第二天保留 A、B、E，卖掉 C、D 共 40%，买入 F、G 共 40%。
    这 40% 的资金从旧股票换到了新股票，单边换手率只记一次，为 0.4。
    第三天持仓不变，换手率为 0。第四天全部卖出，换手率为 1。

    计算时把现金也当成一列，现金权重 = 1 - 当天股票权重之和。
    """
    # TODO 2 股票权重变化绝对值之和，加上现金变化绝对值，再除以 2。
    # 提示：前一天股票权重用 shift(1, fill_value=0)，现金初值为 1。
    stock_change = (weights - weights.shift(1, fill_value=0)).abs().sum(axis=1)
    cash = 1 - weights.sum(axis=1)
    cash_change = (cash - cash.shift(1, fill_value=1)).abs()
    turn_over = (stock_change + cash_change) / 2
    return turn_over


def net_return(gross, bought, sold, fee=0.001):
    """第 3 步：买卖都要交手续费，最后实际赚了多少？

    程序已算好三个按日期排列的 Series。gross 是扣费前的日收益率，
    bought 和 sold 分别是当天买入金额、卖出金额占总资金的比例。
    fee 默认是 0.001，即每交易 1000 元收 1 元。买入和卖出分别收费。

    以第二天为例，假设本金为 100 万元，gross 为 0.001681，毛收益为 1681 元。
    bought 和 sold 都是 0.4，买入 40 万元收 400 元，卖出 40 万元也收 400 元。
    扣费后赚 881 元，所以这一天应返回 881 / 1000000 = 0.000881。

    返回与 gross 索引相同的每日净收益率 Series。只买或只卖时只扣一边的费用。
    """

    # TODO 3 从 gross 中扣除买入和卖出手续费。比例均用小数。
    return gross - bought * fee - sold * fee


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
