"""
我的第一个量化回测脚本：双均线交叉策略 (SMA Crossover)
"""

from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from backtesting.test import GOOG, SMA


class SmaCross(Strategy):
    # 策略参数：短期均线周期 n1，长期均线周期 n2
    n1 = 10
    n2 = 20

    def init(self):
        """
        初始化方法：在回测开始前只执行一次。
        用来预先计算整个历史区间需要用到的技术指标。
        """
        close = self.data.Close  # 每日收盘价序列
        # self.I(...) 是框架提供的指标包装器，用来注册指标并自动画在图上
        self.sma_fast = self.I(SMA, close, self.n1)  # 10日均线（快线）
        self.sma_slow = self.I(SMA, close, self.n2)  # 20日均线（慢线）

    def next(self):
        """
        主循环方法：按时间顺序，每走过一根 K 线（这里是一天）就会自动调用一次。
        在这里编写具体的买卖判断逻辑。
        """
        # 金叉：短期均线从下方上穿长期均线 -> 看涨，买入（做多）
        if crossover(self.sma_fast, self.sma_slow):
            self.buy()

        # 死叉：短期均线从上方下穿长期均线 -> 看跌，卖出（平多并反手做空）
        elif crossover(self.sma_slow, self.sma_fast):
            self.sell()


if __name__ == "__main__":
    # 1. 先看一眼历史行情数据长什么样（前 5 行）
    print("=== 历史行情数据预览 (GOOG 前5行) ===")
    print(GOOG.head())
    print()

    # 2. 创建回测引擎
    # cash=10_000        : 初始资金 10,000 美元（下划线仅用于数字分隔，方便阅读）
    # commission=0.002   : 双边交易手续费率 0.2%（千分之二）
    # exclusive_orders=True : 新信号到来时自动平掉旧仓位，保证同一时间只持有一个方向
    bt = Backtest(
        GOOG,
        SmaCross,
        cash=10_000,
        commission=0.002,
        exclusive_orders=True,
    )

    # 3. 运行回测，拿到统计报告
    stats = bt.run()
    print("=== 回测统计报告 ===")
    print(stats)

    # 4. 生成交互式 HTML 图表报告（可在浏览器中双击打开查看每一笔买卖点）
    bt.plot(filename="my_first_strategy_report.html", open_browser=False)
    print("\n图表已保存至: my_first_strategy_report.html")
