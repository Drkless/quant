r"""练习 03：上 Qlib 前的最后一块底层地基——去极值、市值中性化、换手扣费与非重叠检验

完成本题后，你就手写过工业级多因子研究最核心的全部底层算子，接下来直接上手 Qlib
和真实 A 股数据时，每一层封装你都能一眼看穿。

运行方式：.\.venv\Scripts\python.exe practice_03.py
只修改下面四个函数，每填好一个就运行一次。卡住时再看文件末尾的提示。
"""
from math import isclose

import numpy as np
import pandas as pd


def winsorize_mad(factor_panel, n_mad=3.0):
    """横截面 MAD 去极值（比均值±3倍标准差更抗妖股异常值）。

    规则（按每一天跨股票 axis=1 计算）：
        1. median = 当日所有股票因子值的中位数
        2. mad = 当日 |factor - median| 的中位数
        3. 将当日因子值截断（clip）到 [median - n_mad * mad, median + n_mad * mad]
    返回：
        与 factor_panel 同形状的 DataFrame。
    """
    median = factor_panel.median(axis = 1)
    mad = factor_panel.sub(median, axis = 0).abs().median(axis = 1)
    # TODO 1：按行计算 median 与 mad，并对 factor_panel 做截断。
    return factor_panel.clip(lower = median - n_mad * mad, upper = median + n_mad * mad, axis=0)


def neutralize_by_size(factor_panel, log_mcap_panel):
    """横截面市值中性化：剥离因子中隐藏的“大盘/小盘风格暴露”。

    原理（按每一天跨股票做一元线性回归 y = a + b * x 并取残差）：
        - y 为当日因子值，x 为当日对数市值（log_mcap）
        - 去均值：x_dm = x - mean(x)，y_dm = y - mean(y)
        - 回归斜率：beta = sum(x_dm * y_dm) / sum(x_dm ** 2)
        - 残差（纯因子）：resid = y_dm - beta * x_dm
    返回：
        与 factor_panel 同形状的残差 DataFrame（中性化后每日与 log_mcap 的相关系数应为 0）。
    """
    x_dm = log_mcap_panel.sub(log_mcap_panel.mean(axis = 1), axis = 0)
    y_dm = factor_panel.sub(factor_panel.mean(axis = 1), axis = 0)
    beta = x_dm.mul(y_dm, axis = 0).sum(axis = 1 ) / (x_dm ** 2).sum(axis = 1)
    # TODO 2：按行实现向量化一元线性回归取残差（不要用 for 循环）。
    resid = y_dm.sub(x_dm.mul(beta, axis = 0))
    return resid


def portfolio_turnover(weights_panel):
    """计算每日单边换手率。

    参数：
        weights_panel: DataFrame（日期 × 股票），每日目标持仓权重（例如做多权重和为 1）。
    公式：
        第 t 天的单边换手率 = 0.5 * sum(|w[t] - w[t-1]|)（跨所有股票求和）
        第 0 天没有前一天持仓，保留 NaN。
    返回：
        Series（索引为日期）。
    """
    
    # TODO 3：计算相邻两日权重差的绝对值之和的一半。
    return weights_panel.diff().abs().sum(axis = 1, min_count=1) * 0.5


def non_overlapping_ic_stats(ic_series, hold_days=5):
    """非重叠分桶检验：把重叠的 hold_days 日 IC 序列拆成 hold_days 条独立路径。

    规则：
        - 对 k = 0, 1, ..., hold_days - 1，取子序列 path = ic_series.iloc[k::hold_days]
        - 每条路径分别计算：
            path_mean = path.mean()
            path_ann_icir = (path_mean / path.std(ddof=1)) * np.sqrt(252 / hold_days)
        - 返回字典：
            {
                "mean_ic": 所有路径 path_mean 的平均值,
                "mean_ann_icir": 所有路径 path_ann_icir 的平均值,
                "min_ann_icir": 所有路径 path_ann_icir 的最小值,
                "max_ann_icir": 所有路径 path_ann_icir 的最大值,
            }
    """
    means = []
    ann_icirs = []
    for k in range(hold_days):
        path = ic_series.iloc[k::hold_days]
        path_mean = path.mean()
        path_ann_icir = (path_mean / path.std(ddof=1)) * np.sqrt(252 / hold_days)
        means.append(path_mean)
        ann_icirs.append(path_ann_icir)


        # TODO 4：拆分 hold_days 条非重叠路径并汇总统计。
    return {
        "mean_ic": float(np.mean(means)),
        "mean_ann_icir": float(np.mean(ann_icirs)),
        "min_ann_icir": float(np.min(ann_icirs)),
        "max_ann_icir": float(np.max(ann_icirs)),
    }




def make_realistic_panel(n_days=260, n_stocks=30, seed=7):
    """生成带“妖股异常值 + 小盘股暴露 + 真实微弱 Alpha”的模拟市场面板。"""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2025-01-02", periods=n_days)
    tickers = [f"S{i:02d}" for i in range(1, n_stocks + 1)]

    # 对数市值（缓慢变化）
    base_mcap = np.linspace(21.0, 26.0, n_stocks)
    log_mcap = base_mcap + np.cumsum(rng.normal(0, 0.02, size=(n_days, n_stocks)), axis=0)
    log_mcap_df = pd.DataFrame(log_mcap, index=dates, columns=tickers)

    # 真实 Alpha 信号（缓慢演化）
    pure_alpha = np.zeros((n_days, n_stocks))
    for t in range(1, n_days):
        pure_alpha[t] = 0.85 * pure_alpha[t - 1] + rng.normal(0, 0.5, size=n_stocks)
    pure_alpha_df = pd.DataFrame(pure_alpha, index=dates, columns=tickers)

    # 构造一个“脏因子”：混入了强小盘风格(-log_mcap) + 真实 Alpha + 极端异常值
    size_z = log_mcap_df.sub(log_mcap_df.mean(axis=1), axis=0).div(log_mcap_df.std(axis=1), axis=0)
    raw_factor = -1.2 * size_z + 0.6 * pure_alpha_df + rng.normal(0, 0.4, size=(n_days, n_stocks))
    # 注入几个妖股极端异常值
    raw_factor.iloc[10, 0] = 50.0
    raw_factor.iloc[50, 5] = -40.0
    raw_factor.iloc[120, 12] = 60.0

    # 收益率：同时受小盘风格波动 + 真实 Alpha + 噪声驱动
    size_factor_ret = rng.normal(-0.0005, 0.006, size=(n_days, 1))  # 小盘风格大起大落
    daily_ret = (
        size_factor_ret * (-size_z.values)
        + 0.0012 * pure_alpha_df.values
        + rng.normal(0, 0.015, size=(n_days, n_stocks))
    )
    prices = pd.DataFrame(100.0 * np.exp(np.cumsum(daily_ret, axis=0)), index=dates, columns=tickers)
    return prices, log_mcap_df, raw_factor


def check_frame(result, expected, step, hint):
    if result is None:
        print(f"下一步：完成 TODO {step}。{hint}")
        return False
    try:
        pd.testing.assert_frame_equal(result, expected, check_dtype=False, atol=1e-6)
    except AssertionError as error:
        print(f"第 {step} 步再检查一下。{hint}\n{error}")
        return False
    print(f"第 {step} 步小样本通过。")
    return True


def check_series(result, expected, step, hint):
    if result is None:
        print(f"下一步：完成 TODO {step}。{hint}")
        return False
    try:
        pd.testing.assert_series_equal(result, expected, check_names=False,
                                       check_dtype=False, atol=1e-6)
    except AssertionError as error:
        print(f"第 {step} 步再检查一下。{hint}\n{error}")
        return False
    print(f"第 {step} 步小样本通过。")
    return True


def main():
    # --- 1. 小样本单元测试 ---
    idx2 = pd.date_range("2025-01-01", periods=2)
    f_out = pd.DataFrame(
        {"A": [1.0, 10.0], "B": [2.0, 11.0], "C": [3.0, 12.0], "D": [4.0, 13.0], "E": [100.0, -50.0]},
        index=idx2,
    )
    # 第 1 行: median=3, |x-3|=[2,1,0,1,97] -> mad=1 -> [0, 6]
    # 第 2 行: median=11, |x-11|=[1,0,1,2,61] -> mad=1 -> [8, 14]
    exp_mad = pd.DataFrame(
        {"A": [1.0, 10.0], "B": [2.0, 11.0], "C": [3.0, 12.0], "D": [4.0, 13.0], "E": [6.0, 8.0]},
        index=idx2,
    )
    if not check_frame(
        winsorize_mad(f_out, n_mad=3.0),
        exp_mad,
        1,
        "用 median = factor_panel.median(axis=1)，再算 mad，最后 .clip(lower=..., upper=..., axis=0)。",
    ):
        return

    # 第 1 行 y = 2*x + [1, -1, 0] -> 残差应为 [1, -1, 0] (这里 x=[1,2,3], y=[3,3,6] -> mean_x=2, mean_y=4, beta=1.5)
    x_small = pd.DataFrame({"A": [1.0, 1.0], "B": [2.0, 2.0], "C": [3.0, 3.0]}, index=idx2)
    y_small = pd.DataFrame({"A": [2.0, 10.0], "B": [4.0, 20.0], "C": [6.0, 30.0]}, index=idx2)
    # y 完全由 x 线性决定 -> 残差全为 0
    exp_neut = pd.DataFrame({"A": [0.0, 0.0], "B": [0.0, 0.0], "C": [0.0, 0.0]}, index=idx2)
    if not check_frame(
        neutralize_by_size(y_small, x_small),
        exp_neut,
        2,
        "如果因子完全等于 2*log_mcap，中性化剥离市值后残差应全为 0。",
    ):
        return

    w_small = pd.DataFrame(
        {"A": [0.5, 0.5, 0.0], "B": [0.5, 0.5, 1.0]},
        index=pd.date_range("2025-01-01", periods=3),
    )
    # 第 0 天 NaN；第 1 天无变化 -> 0.0；第 2 天 A 卖 0.5、B 买 0.5 -> 单边换手 0.5
    exp_to = pd.Series([np.nan, 0.0, 0.5], index=w_small.index)
    if not check_series(
        portfolio_turnover(w_small),
        exp_to,
        3,
        "先 weights_panel.diff().abs().sum(axis=1) * 0.5，注意第 0 行保持 NaN。",
    ):
        return

    ic_test = pd.Series([0.05, 0.01, 0.05, 0.01, 0.07, 0.03, 0.07, 0.03])
    res_no = non_overlapping_ic_stats(ic_test, hold_days=2)
    if res_no is None:
        print("下一步：完成 TODO 4。把 ic_series 按 k::hold_days 拆成多条路径分别统计。")
        return
    # path0=[0.05,0.05,0.07,0.07] mean=0.06, path1=[0.01,0.01,0.03,0.03] mean=0.02 -> mean_ic=0.04
    if not (isinstance(res_no, dict) and isclose(res_no["mean_ic"], 0.04, abs_tol=1e-6)):
        print(f"第 4 步再检查一下。期望 mean_ic=0.04，实际得到：{res_no}")
        return
    print("第 4 步小样本通过。")

    # --- 2. 完整流程对比：脏因子 vs 预处理+中性化后的纯因子 ---
    prices, log_mcap, raw_factor = make_realistic_panel()
    hold_days = 5
    fwd_5d = prices.shift(-hold_days) / prices - 1
    fwd_1d = prices.shift(-1) / prices - 1

    clean_factor = winsorize_mad(raw_factor, n_mad=3.0)
    pure_factor = neutralize_by_size(clean_factor, log_mcap)

    raw_size_corr = raw_factor.corrwith(log_mcap, axis=1).mean()
    pure_size_corr = pure_factor.corrwith(log_mcap, axis=1).mean()

    print("\n=== 1) 市值中性化前后对比 ===")
    print(f"原始脏因子与对数市值平均相关性 : {raw_size_corr:+.4f}  （严重混入小盘股风格！）")
    print(f"中性化后纯因子与市值平均相关性 : {pure_size_corr:+.4f}  （风格暴露已清零）")

    # 计算 5 日 RankIC：对比“天真重叠年化” vs “5 路径非重叠年化”
    valid_idx = pure_factor.dropna().index.intersection(fwd_5d.dropna().index)
    f_rank = pure_factor.loc[valid_idx].rank(axis=1)
    r_rank = fwd_5d.loc[valid_idx].rank(axis=1)
    ic_5d = f_rank.corrwith(r_rank, axis=1)

    naive_ann_icir = (ic_5d.mean() / ic_5d.std(ddof=1)) * np.sqrt(252)
    real_stats = non_overlapping_ic_stats(ic_5d, hold_days=hold_days)

    print("\n=== 2) 重叠窗口虚胖 vs 非重叠真实年化 ICIR ===")
    print(f"错误算法（重叠序列直接乘 sqrt(252)） : {naive_ann_icir:+.2f}  <-- 严重虚高！")
    print(f"正确算法（5条非重叠路径平均年化）    : {real_stats['mean_ann_icir']:+.2f} "
          f"（最差路径 {real_stats['min_ann_icir']:+.2f} ~ 最好路径 {real_stats['max_ann_icir']:+.2f}）")

    # 计算日频 Top 20% 做多组合的换手率与扣费前后收益对比
    pct = pure_factor.rank(axis=1, pct=True)
    long_mask = pct > 0.8
    weights = long_mask.div(long_mask.sum(axis=1), axis=0).fillna(0.0)
    to = portfolio_turnover(weights)

    gross_daily = (weights * fwd_1d).sum(axis=1).dropna()
    cost_rate = 0.002  # 双边千分之二（单边千分之一，按单边换手 * 双边费率计算单日总摩擦成本）
    net_daily = gross_daily - to.reindex(gross_daily.index).fillna(0.0) * cost_rate

    print("\n=== 3) 日频 Top 20% 组合：换手率与扣费前后对比 ===")
    print(f"日均单边换手率 : {to.mean():.2%}")
    print(f"扣费前累计收益 : {(1 + gross_daily).prod() - 1:+.2%}")
    print(f"扣费后累计收益 : {(1 + net_daily).prod() - 1:+.2%}  （按双边 0.2% 成本扣除）")


if __name__ == "__main__":
    main()

# 提示 1：
#   median = factor_panel.median(axis=1)
#   mad = factor_panel.sub(median, axis=0).abs().median(axis=1)
#   return factor_panel.clip(lower=median - n_mad * mad, upper=median + n_mad * mad, axis=0)
#
# 提示 2：
#   x_dm = log_mcap_panel.sub(log_mcap_panel.mean(axis=1), axis=0)
#   y_dm = factor_panel.sub(factor_panel.mean(axis=1), axis=0)
#   beta = (x_dm * y_dm).sum(axis=1) / (x_dm ** 2).sum(axis=1)
#   return y_dm.sub(x_dm.mul(beta, axis=0))
#
# 提示 3：
#   weights_panel.diff().abs().sum(axis=1, min_count=1) * 0.5
#   （注意：如果不加 min_count=1，全 NaN 的第 0 行求和会变成 0.0 而不是 NaN！）
#
# 提示 4：
#   paths = [ic_series.iloc[k::hold_days] for k in range(hold_days)]
#   means = [p.mean() for p in paths]
#   ann_icirs = [(p.mean() / p.std(ddof=1)) * np.sqrt(252 / hold_days) for p in paths]
#   return {"mean_ic": float(np.mean(means)), "mean_ann_icir": float(np.mean(ann_icirs)),
#           "min_ann_icir": float(np.min(ann_icirs)), "max_ann_icir": float(np.max(ann_icirs))}
