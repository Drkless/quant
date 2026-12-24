"""Qlib 模拟成交和报表。初学时只需要改 strategy_lab.py。"""
import pandas as pd
from qlib.backtest import backtest
from qlib.backtest.executor import SimulatorExecutor
from qlib.contrib.strategy import TopkDropoutStrategy
from qlib.backtest.decision import Order, TradeDecisionWO


class Recorder(SimulatorExecutor):
    def __init__(self):
        super().__init__(time_per_step="day", generate_portfolio_metrics=True)
        self.trades = []

    def _collect_data(self, trade_decision, level=0):
        fills, info = super()._collect_data(trade_decision, level)
        for order, value, cost, price in fills:
            if value:
                side = "买入" if order.direction == Order.BUY else "卖出"
                self.trades.append((order.start_time, order.stock_id, side, value, cost))
        return fills, info


def simulate(score, count, interval, cash, fee):
    class Periodic(TopkDropoutStrategy):
        def generate_trade_decision(self, execute_result=None):
            if self.trade_calendar.get_trade_step() % interval:
                return TradeDecisionWO([], self)
            return super().generate_trade_decision(execute_result)

    # Qlib 的 TopkDropoutStrategy 自动读取上个交易日的分数，不再额外 shift。
    signal = score.stack().rename("score")
    strategy = Periodic(signal=signal, topk=count, n_drop=count, risk_degree=1.)
    executor = Recorder()
    metrics, _ = backtest(
        start_time="2015-01-05", end_time="2020-09-24", strategy=strategy,
        executor=executor, account=cash, benchmark="SH000300",
        exchange_kwargs=dict(codes=list(score.columns), deal_price="close",
                             limit_threshold=.095, open_cost=fee, close_cost=fee, min_cost=0),
    )
    report, _ = metrics["1day"]
    trades = pd.DataFrame(executor.trades, columns=["成交日", "股票", "方向", "成交额", "费用"])
    if trades.empty:
        raise ValueError("没有成交，请检查打分和行情范围。")
    return report, trades


def write_report(runs, output, lookback, count, interval, cash, fee):
    import numpy as np
    from bokeh.embed import file_html
    from bokeh.models import NumeralTickFormatter
    from bokeh.plotting import figure
    from bokeh.resources import INLINE

    values, costs = {}, {}
    first = next(iter(runs.values()))[0]
    benchmark = (1 + first["bench"]).cumprod() * cash
    for name, (report, trades) in runs.items():
        values[name] = report["account"]
        costs[name] = trades["费用"].sum()
        assert np.isclose(costs[name], report["total_cost"].iloc[-1])
        assert np.allclose(report["account"], cash * (1 + report["return"] - report["cost"]).cumprod())
        trades.to_csv(output / f"{name}成交.csv", index=False, encoding="utf-8-sig")
    values["沪深300"] = benchmark
    costs["沪深300"] = 0
    nav = pd.DataFrame(values)
    assert not nav.isna().any().any()
    nav.to_csv(output / "每日资产.csv", encoding="utf-8-sig")
    drawdown = nav / nav.cummax().clip(lower=cash) - 1
    daily = nav / nav.shift(1, fill_value=cash) - 1
    yearly = (1 + daily).groupby(daily.index.year).prod() - 1
    yearly.to_csv(output / "逐年收益.csv", encoding="utf-8-sig")
    total = nav.iloc[-1] / cash - 1
    summary = pd.DataFrame({
        "期末资产（元）": nav.iloc[-1], "盈亏（元）": nav.iloc[-1] - cash,
        "累计收益": total, "与指数收益之差": total - total["沪深300"],
        "年化收益": (1 + total)**(252 / len(nav)) - 1,
        "最大回撤": drawdown.min(), "夏普比率": daily.mean() / daily.std() * np.sqrt(252),
        "费用（元）": pd.Series(costs),
    })
    summary.to_csv(output / "汇总.csv", encoding="utf-8-sig")
    print(summary.to_string(float_format=lambda x: f"{x:,.4f}"))
    print(yearly.to_string(float_format=lambda x: f"{x:.2%}"))
    for col in summary:
        fmt = "{:,.0f}" if "元" in col else "{:.2f}" if col == "夏普比率" else "{:+.2%}"
        summary[col] = summary[col].map(fmt.format)
    chart = figure(x_axis_type="datetime", height=390, sizing_mode="stretch_width",
                   tools="xpan,xwheel_zoom,reset,save", toolbar_location="above")
    for name, color in zip(nav, ["#007563", "#b95319", "#ad3671", "#4854c4", "#687683"]):
        chart.line(nav.index, nav[name] / 10000, color=color, line_width=2, legend_label=name)
    chart.yaxis.axis_label = "账户资产（万元）"
    chart.yaxis.formatter = NumeralTickFormatter(format="0,0.0")
    chart.legend.location = "top_left"
    chart.legend.click_policy = "hide"
    page = file_html(chart, INLINE, "选股实验室")
    body = f"""
    <style>body{{max-width:1160px;margin:32px auto;padding:0 18px;color:#183246;
    font:15px/1.7 'Microsoft YaHei',sans-serif}}table{{width:100%;border-collapse:collapse;
    font-variant-numeric:tabular-nums}}td,th{{text-align:right;padding:9px;border-bottom:1px solid #dae3e5}}
    th{{background:#eef5f5}}small{{color:#14675d}}section{{overflow:auto}}</style>
    <small>沪深 300 历史成分股　/　{nav.index[0]:%Y-%m-%d} 至 {nav.index[-1]:%Y-%m-%d}</small>
    <h1>同样的本金，换个选股方法会怎样？</h1>
    <p>本金 {cash:,.0f} 元 · 回看 {lookback} 日 · 目标 {count} 只 · 每 {interval} 个交易日选股 · 买卖各 {fee:.3%}</p>
    <section>{summary.to_html(border=0)}</section>
    <p>反转选近期涨幅最低的股票，动量选涨幅最高的股票。低波动选近 20 日涨跌最平稳的股票。
    双因子用你写的 my_score 合并反转和稳定性排名。对比低波动和双因子两行，看看加入反转分后发生了什么。</p>
    <h2>账户走势</h2>点击图例可隐藏或恢复一条曲线。
    """
    end = f"""<h2>逐年收益</h2><section>{yearly.to_html(border=0, float_format=lambda x:f'{x:+.2%}')}</section>
    <p>末年只到 9 月。最大回撤指从此前最高资产跌到谷底的幅度，含初始本金。
    年化按 252 个交易日折算，夏普按无风险利率为零估计。</p>
    <p>指数为价格基准，不计交易成本。策略按上一交易日收盘分数、下一交易日收盘模拟成交，
    期末不清仓。统一用 9.5% 阈值近似涨跌停，未模拟滑点、冲击、最低佣金及额外税费。
    历史对照无法证明当前能盈利。成交明细见同目录 CSV。</p>"""
    page = page.replace("<body>", "<body>" + body, 1).replace("</body>", end + "</body>")
    (output / "报告.html").write_text(page, encoding="utf-8")
    print(output / "报告.html")
