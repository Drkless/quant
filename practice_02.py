r"""练习 02：多标的横截面多因子研究入门（面板数据、标准化、RankIC 与多空分层）

从“单只股票画双均线”迈向工业级多因子研究的第一步。
在项目根目录运行 .\.venv\Scripts\python.exe practice_02.py
只修改下面四个函数，每填好一个就运行一次。卡住时再看文件末尾的提示。
"""
import numpy as np
import pandas as pd


def momentum_factor(close_panel, lookback):
    """计算每只股票过去 lookback 个交易日的动量（历史收益率）。

    参数：
        close_panel: DataFrame，行索引为日期，列为股票代码，值为收盘价。
        lookback: 整数，回看天数。
    返回：
        与 close_panel 同形状的 DataFrame：第 t 天的因子值 = close[t] / close[t-lookback] - 1。
        前 lookback 行数据不足，保留 NaN。
    """
    # TODO 1：使用历史收盘价计算过去 lookback 天收益率（严禁使用未来数据）。
    return  close_panel / close_panel.shift(lookback) - 1



def cross_sectional_zscore(factor_panel):
    """对因子面板做“横截面 Z-Score 标准化”。

    要求：
        对每一天（每一行），跨所有股票计算当日均值 mean 和样本标准差 std（ddof=1），
        返回 (factor - mean) / std。
    注意：
        是跨股票（axis=1），不是跨时间（axis=0）！
    """
    # TODO 2：按行计算均值和标准差，并做标准化。
    mean = factor_panel.mean(axis=1)
    std = factor_panel.std(axis=1,ddof=1)
    return factor_panel.sub(mean, axis = 0).div(std, axis = 0)


def daily_rank_ic(factor_panel, forward_ret_panel):
    """计算每一天的横截面 RankIC（斯皮尔曼秩相关系数）。

    参数：
        factor_panel: DataFrame（日期 × 股票），第 t 天的因子值。
        forward_ret_panel: DataFrame（日期 × 股票），已对齐到第 t 天的未来收益率。
    返回：
        Series（索引为日期），每天为当天所有股票因子排名与未来收益排名的皮尔逊相关系数。
        （说明：用排名再求皮尔逊相关，不依赖 scipy，且等价于无并列时的 Spearman 相关。）
    """
    # TODO 3：先将两个面板按行排名（axis=1），再按行计算相关系数。
    factor_rank = factor_panel.rank(axis=1, pct=True)
    ret_rank = forward_ret_panel.rank(axis=1, pct=True)
    return factor_rank.corrwith(ret_rank, axis=1)


def long_short_return(factor_panel, forward_ret_panel, top_pct=0.2):
    """计算每一天的“多空分层组合收益”（Top 组均值 - Bottom 组均值）。

    规则（基于当日因子百分位排名 rank_pct = factor_panel.rank(axis=1, pct=True)）：
        - 做多组（Top）：rank_pct > 1 - top_pct
        - 做空组（Bottom）：rank_pct <= top_pct
        - 当日多空收益 = 做多组未来收益均值 - 做空组未来收益均值
    返回：
        Series（索引为日期）。
    """
    rank_pct = factor_panel.rank(axis=1, pct=True)
    long_rank = rank_pct > 1 - top_pct
    short_rank = rank_pct <= top_pct
    long_mean = forward_ret_panel.where(long_rank).mean(axis=1)
    short_mean = forward_ret_panel.where(short_rank).mean(axis=1)
    return long_mean - short_mean   
    # TODO 4：构造做多/做空掩码，计算每日多空收益差. 



def make_synthetic_market(n_days=260, n_stocks=20, seed=42):
    """生成带微弱真实动量信号的模拟多股票市场面板（纯离线，不依赖外部网络）。"""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2025-01-02", periods=n_days)
    tickers = [f"S{i:02d}" for i in range(1, n_stocks + 1)]

    # 模拟：每只股票有缓慢漂移的潜在动量状态 + 共同市场波动 + 个股噪声
    market_ret = rng.normal(0.0003, 0.010, size=(n_days, 1))
    latent_trend = np.zeros((n_days, n_stocks))
    for t in range(1, n_days):
        latent_trend[t] = 0.92 * latent_trend[t - 1] + rng.normal(0, 0.0018, size=n_stocks)
    idio_noise = rng.normal(0, 0.015, size=(n_days, n_stocks))

    daily_ret = market_ret + latent_trend + idio_noise
    prices = 100.0 * np.exp(np.cumsum(daily_ret, axis=0))
    return pd.DataFrame(prices, index=dates, columns=tickers)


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
    small_close = pd.DataFrame(
        {"A": [10.0, 11.0, 12.1], "B": [20.0, 20.0, 18.0]},
        index=pd.date_range("2025-01-01", periods=3),
    )
    expected_mom = pd.DataFrame(
        {"A": [np.nan, 0.10, 0.10], "B": [np.nan, 0.00, -0.10]},
        index=small_close.index,
    )
    if not check_frame(
        momentum_factor(small_close, 1),
        expected_mom,
        1,
        "试试 close_panel.pct_change(lookback)。",
    ):
        return

    small_fac = pd.DataFrame(
        {"A": [1.0, 10.0], "B": [2.0, 20.0], "C": [3.0, 30.0]},
        index=pd.date_range("2025-01-01", periods=2),
    )
    expected_z = pd.DataFrame(
        {"A": [-1.0, -1.0], "B": [0.0, 0.0], "C": [1.0, 1.0]},
        index=small_fac.index,
    )
    if not check_frame(
        cross_sectional_zscore(small_fac),
        expected_z,
        2,
        "按行求 mean/std 时用 axis=1，并用 .sub(..., axis=0) / .div(..., axis=0) 对齐。",
    ):
        return

    small_ret = pd.DataFrame(
        {"A": [0.01, 0.05], "B": [0.02, 0.02], "C": [0.03, -0.01]},
        index=small_fac.index,
    )
    expected_ic = pd.Series([1.0, -1.0], index=small_fac.index)
    if not check_series(
        daily_rank_ic(small_fac, small_ret),
        expected_ic,
        3,
        "第 1 天因子与收益完全同序(IC=1)，第 2 天完全反序(IC=-1)。",
    ):
        return

    fac_5 = pd.DataFrame(
        {"S1": [1, 5], "S2": [2, 4], "S3": [3, 3], "S4": [4, 2], "S5": [5, 1]},
        index=pd.date_range("2025-01-01", periods=2),
    )
    ret_5 = pd.DataFrame(
        {"S1": [-0.02, 0.05], "S2": [0.00, 0.01], "S3": [0.01, 0.00], "S4": [0.02, -0.01], "S5": [0.04, -0.03]},
        index=fac_5.index,
    )
    # 第 1 天：Top=S5(0.04), Bottom=S1(-0.02) -> 0.06
    # 第 2 天：Top=S1(0.05), Bottom=S5(-0.03) -> 0.08
    expected_ls = pd.Series([0.06, 0.08], index=fac_5.index)
    if not check_series(
        long_short_return(fac_5, ret_5, top_pct=0.2),
        expected_ls,
        4,
        "用 factor_panel.rank(axis=1, pct=True) 生成百分位排名，再配合 .where() 取均值。",
    ):
        return

    # --- 2. 模拟全市场横截面因子评估报告 ---
    close_panel = make_synthetic_market()
    lookback = 20
    hold_days = 5

    raw_factor = momentum_factor(close_panel, lookback)
    z_factor = cross_sectional_zscore(raw_factor)
    # 对齐未来 hold_days 收益：第 t 天收盘算完因子，评估 t 到 t+hold_days 的收益
    fwd_ret = close_panel.shift(-hold_days) / close_panel - 1

    valid_idx = z_factor.dropna().index.intersection(fwd_ret.dropna().index)
    z_factor = z_factor.loc[valid_idx]
    fwd_ret = fwd_ret.loc[valid_idx]

    ic_series = daily_rank_ic(z_factor, fwd_ret)
    ls_series = long_short_return(z_factor, fwd_ret, top_pct=0.2)

    ic_mean = ic_series.mean()
    ic_std = ic_series.std()
    icir = ic_mean / ic_std
    ic_pos_rate = (ic_series > 0).mean()

    print("\n=== 20 股票 × 260 交易日 动量因子横截面评估报告 ===")
    print(f"有效评估日数 : {len(valid_idx)}")
    print(f"RankIC 均值  : {ic_mean:+.4f}  （实战日频/周频因子通常 > 0.03 就值得深入研究）")
    print(f"RankIC 标准差: {ic_std:.4f}")
    print(f"ICIR         : {icir:+.4f}  （RankIC 均值 / 标准差，衡量因子稳定性）")
    print(f"RankIC > 0   : {ic_pos_rate:.2%}")
    print(f"5日多空均值  : {ls_series.mean():+.2%}  （Top 20% 均值 - Bottom 20% 均值，未扣费用）")
    print(f"多空胜率     : {(ls_series > 0).mean():.2%}")

    print("\n=== 研究员思考题（不用写代码，但面试和实盘必考） ===")
    print("1. 为什么横截面研究里更常用 RankIC，而不是普通皮尔逊 IC？")
    print("2. 如果某因子 RankIC=+0.04，但每天换手率高达 80%，扣掉交易成本后还能赚钱吗？")
    print("3. 本题用 shift(-hold_days) 评估 5 日收益，每天都在算 5 日窗口，窗口重叠会对 ICIR 估计有什么影响？")


if __name__ == "__main__":
    main()

# 提示 1：close_panel.pct_change(lookback) 会自动对每一列按时间轴计算收益率。
# 提示 2：mean = factor_panel.mean(axis=1); std = factor_panel.std(axis=1)
#         return factor_panel.sub(mean, axis=0).div(std, axis=0)
# 提示 3：f_rank = factor_panel.rank(axis=1); r_rank = forward_ret_panel.rank(axis=1)
#         return f_rank.corrwith(r_rank, axis=1)
# 提示 4：pct = factor_panel.rank(axis=1, pct=True)
#         long_ret = forward_ret_panel.where(pct > 1 - top_pct).mean(axis=1)
#         short_ret = forward_ret_panel.where(pct <= top_pct).mean(axis=1)
#         return long_ret - short_ret
