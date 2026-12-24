# 同样的 100 万，少换几次股票能多留多少钱？

先看 [每 5 天调仓](lab_results/L5_K10_H5_F0.001_C1000000/报告.html) 和 [每 20 天调仓](lab_results/L5_K10_H20_F0.001_C1000000/报告.html)。报告由本机生成，下载新仓库后需要先运行。点击图例可以隐藏曲线。

## 先试一次

在项目根目录运行下面一行，用已有的 Qlib 行情回测，不连接券商。

```powershell
.\.venv\Scripts\python.exe -X utf8 strategy_lab.py
```

1. 打开终端末尾打印的报告路径。先看期末资产是否高于本金，再看同期沪深 300。如果指数涨 30%，策略涨 10%，你赚了钱，也少赚了 20 个百分点。
2. 看最大回撤。假设账户从 120 万跌到 72 万，回撤就是 40%。即使最后回到 120 万，这段下跌也真实存在于模拟路径里。
3. 在 [strategy_lab.py](strategy_lab.py) 把 `HOLD_DAYS` 从 5 改到 20，重新运行。比较同一策略两份报告中的费用和逐年收益。调仓日期变了，持有的股票也会变，收益差不能全归因于手续费。
4. 想单独看费用影响，就保持其他参数不变，把 `FEE` 改为 0 再跑。费用会影响下一次可买金额，最终资产差不一定等于费用总和。默认费用是教学假设。

不同参数的结果分目录保存。相同参数下修改打分函数会覆盖原报告，比较前先另存。CSV 中资产和费用单位为元，收益率用小数表示。成交明细仅列实际模拟成交的订单。

## 回头做练习 07

打开 [practice_07.py](practice_07.py)，给四只股票打分，再选前两名。可以先跳过，实战默认用参考打分。练习通过后，在实战文件中将两处 `reference_score` 改成 `my_score`。实战一次传入多天的表，每行是一天，逐项加权的写法同样适用。选前几名交给 Qlib，练习中的 `pick` 只帮你理解排序。

```powershell
.\.venv\Scripts\python.exe -X utf8 practice_07.py
```

## 公开研究怎么借鉴

| 公开做法 | 这次怎么用 | 差别 |
|---|---|---|
| [French 的短期反转因子](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/Data_Library/det_st_rev_factor_daily.html)按市值与近期收益分组，对比弱股与强股 | 用同一候选池分别持有弱股和强股 | 这里做 A 股多头组合，窗口、权重和市场都不同 |
| [微软 Qlib 工作流](https://github.com/microsoft/qlib/blob/main/examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml)用 Alpha158 和 LightGBM 生成分数，[组合策略](https://qlib.readthedocs.io/en/latest/component/strategy.html)把分数转成订单 | 直接复用 TopkDropoutStrategy 和模拟交易所，只写打分和调仓间隔 | 双因子模型是等权打分。想进阶可读仓库里的 [机器学习示例](qlib_01_alpha158_lgbm.py)，比较前先统一日期、费用和持股数 |
| [AQR 的交易成本研究](https://www.aqr.com/insights/research/working-paper/trading-costs-of-asset-pricing-anomalies)用机构成交数据检验策略扣费后还剩多少收益 | 并排看不同调仓频率的成交、费用和净收益 | 他们的市场、资金规模和成本模型与这里不同，不能直接套用结论 |

## 哪些地方会影响判断

使用本地沪深 300 历史成分股，候选股需有回看期涨幅和连续 20 日收益。信号日收盘打分，下一交易日收盘尝试成交。每次允许替换最多目标数量的股票，仍入选的继续持有，不强制恢复等权。停牌、涨跌停或现金不足可能使实际只数偏离目标。基准是 SH000300 价格指数，与练习 06 的等权组合不同。

截至本次实验，本地日历到 2020-09-25，回测留出最后一个交易日。所有展示年份都已看过。下一步先写下准备固定的规则和比较基准，再用更新的历史成分、复权行情和对应时期的交易成本做独立检验。记录模拟订单能否成交、滑点和回撤，再判断是否值得继续。不能从这两张历史报告推断今天买哪只股票会赚钱。
