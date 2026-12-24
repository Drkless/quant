r"""直接运行 .\.venv\Scripts\python.exe -X utf8 strategy_lab.py"""
from pathlib import Path

import pandas as pd

from practice_07 import my_score

# 第一次直接跑。第二次只把 HOLD_DAYS 改为 20，观察费用、收益和回撤。
LOOKBACK = 5          # 看过去几个交易日的涨幅
STOCK_COUNT = 10      # 目标持股数量
HOLD_DAYS = 5         # 每隔几个交易日重新选股，仍入选的可以继续持有
INITIAL_CASH = 1_000_000
FEE = 0.001           # 模拟买卖各收千分之一
ROOT = Path(__file__).resolve().parent


def scores(close):
    """每行是交易日，每列是一只股票。四种规则使用相同的候选股票。"""
    change = close.pct_change(LOOKBACK, fill_method=None)
    volatility = close.pct_change(fill_method=None).rolling(20).std()
    valid = change.notna() & volatility.notna()
    reversal = change.where(valid).rank(axis=1, ascending=False, pct=True)
    stability = volatility.where(valid).rank(axis=1, ascending=False, pct=True)
    return {"反转": reversal, "动量": -reversal, "低波动": stability,
            "双因子": my_score(reversal, stability)}


def main():
    import qlib
    from qlib.data import D
    from lab_report import simulate, write_report

    if min(LOOKBACK, HOLD_DAYS, STOCK_COUNT, INITIAL_CASH) <= 0 or FEE < 0:
        raise ValueError("天数、只数和本金必须为正，费率不能为负。")
    qlib.init(provider_uri=str(ROOT / "qlib_data/cn_data"), region="cn", kernels=1)
    raw = D.features(D.instruments("csi300"), ["$close"], start_time="2013-01-01",
                     end_time="2020-09-25", freq="day")
    close = raw["$close"].unstack("instrument").sort_index()
    params = dict(count=STOCK_COUNT, interval=HOLD_DAYS, cash=INITIAL_CASH, fee=FEE)
    output = ROOT / "lab_results" / "factor_check" / f"L{LOOKBACK}_K{STOCK_COUNT}_H{HOLD_DAYS}_F{FEE}_C{INITIAL_CASH}"
    output.mkdir(parents=True, exist_ok=True)
    signals = scores(close)
    # 取首次调仓前一个交易日，展示从两个排名分到候选名单的过程。
    day = close.index[close.index < "2015-01-05"][-1]
    example = pd.DataFrame({k: signals[k].loc[day] for k in ("反转", "低波动", "双因子")})
    example = example.dropna().sort_values("双因子", ascending=False)
    example.columns = ["反转分", "稳定分", "综合分"]
    print(f"{day.date()} 双因子候选前 {STOCK_COUNT} 名（实际成交见明细）")
    print(example.head(STOCK_COUNT).round(4))
    example.to_csv(output / "首次选股排名.csv", encoding="utf-8-sig")
    runs = {}
    for name, score in signals.items():
        print(f"正在回测 {name}", flush=True)
        runs[name] = simulate(score, **params)
    write_report(runs, output, LOOKBACK, **params)


if __name__ == "__main__":
    main()
