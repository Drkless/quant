r"""Qlib 实战 01：真实 A 股沪深 300（CSI300）Alpha158 + LightGBM 多因子全流程

把你在 practice_01 ~ practice_03 里亲手写过的所有底层模块，无缝映射到工业级 Qlib 框架：
  - 数据面板 & 复权   -> Qlib Provider (qlib_data/cn_data)
  - 因子构造          -> Alpha158（微软内置 158 个经典量价因子）
  - 去极值 & 标准化   -> RobustZScoreNorm / CSRankNorm（对应 practice_02 & 03）
  - 机器学习合成因子  -> LightGBM（严格按 Train / Valid / Test 时间切分，杜绝未来泄露）
  - 控制换手 & 扣费   -> TopkDropoutStrategy（topk=50, n_drop=5）+ 涨跌停 & 双边费率

运行方式：.\.venv\Scripts\python.exe qlib_01_alpha158_lgbm.py
"""
import os
from pathlib import Path

# 兼容 MLflow 3.x：允许 Qlib 默认的本地 ./mlruns 文件实验记录，并静默无关提示
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

import numpy as np
import pandas as pd
import qlib
from qlib.backtest import backtest, executor
from qlib.constant import REG_CN
from qlib.contrib.data.handler import Alpha158
from qlib.contrib.evaluate import risk_analysis
from qlib.contrib.model.gbdt import LGBModel
from qlib.contrib.strategy import TopkDropoutStrategy
from qlib.data.dataset import DatasetH


def main():
    # 1. 初始化 Qlib，指向本地下载好的 A 股日频数据包
    provider_uri = str(Path("qlib_data/cn_data").resolve())
    qlib.init(provider_uri=provider_uri, region=REG_CN)

    market = "csi300"
    benchmark = "SH000300"

    # 严格按时间顺序切分：训练集(2015-2017) -> 验证集调停(2018) -> 纯样本外测试集(2019-2020.08)
    data_handler_config = {
        "start_time": "2015-01-01",
        "end_time": "2020-08-01",
        "fit_start_time": "2015-01-01",
        "fit_end_time": "2017-12-31",
        "instruments": market,
    }

    print("=== [1/4] 构建 Alpha158 因子数据集（沪深 300 真实历史行情） ===")
    handler = Alpha158(**data_handler_config)
    dataset = DatasetH(
        handler=handler,
        segments={
            "train": ("2015-01-01", "2017-12-31"),
            "valid": ("2018-01-01", "2018-12-31"),
            "test": ("2019-01-01", "2020-08-01"),
        },
    )

    print("=== [2/4] 训练 LightGBM 多因子合成模型（Valid 集早停防过拟合） ===")
    model = LGBModel(
        loss="mse",
        colsample_bytree=0.8879,
        learning_rate=0.0421,
        subsample=0.8789,
        lambda_l1=205.6999,
        lambda_l2=580.9768,
        max_depth=8,
        num_leaves=210,
        num_threads=4,
    )
    model.fit(dataset)

    print("=== [3/4] 在纯样本外测试集（2019-01 ~ 2020-08）生成预测打分并计算 RankIC ===")
    pred = model.predict(dataset)
    if isinstance(pred, pd.Series):
        pred_series = pred
    else:
        pred_series = pred.iloc[:, 0]

    # 取出测试集真实标签（未来 1 日收益率），用我们在 practice_02 学过的 RankIC 检验模型
    label_df = dataset.prepare("test", col_set="label")
    label_series = label_df.iloc[:, 0]

    eval_df = pd.DataFrame({"score": pred_series, "label": label_series}).dropna()
    daily_rank_ic = eval_df.groupby(level="datetime").apply(
        lambda g: g["score"].rank().corr(g["label"].rank())
    )
    ic_mean = daily_rank_ic.mean()
    ic_std = daily_rank_ic.std(ddof=1)
    ann_icir = (ic_mean / ic_std) * np.sqrt(252)

    print("\n--- 样本外（2019-01 ~ 2020-08）模型信号质量 ---")
    print(f"测试交易日数 : {len(daily_rank_ic)}")
    print(f"日均 RankIC  : {ic_mean:+.4f}")
    print(f"RankIC 标准差: {ic_std:.4f}")
    print(f"年化 ICIR    : {ann_icir:+.4f}")
    print(f"RankIC > 0   : {(daily_rank_ic > 0).mean():.2%}")

    print("\n=== [4/4] 运行 TopkDropout 扣费回测（模拟真实 A 股涨跌停与交易成本） ===")
    # TopkDropoutStrategy：固定持有得分最高的前 50 只股票，每天最多换掉 5 只（严格控换手！）
    strategy_config = {
        "signal": pred_series,
        "topk": 50,
        "n_drop": 5,
    }
    strategy = TopkDropoutStrategy(**strategy_config)

    executor_obj = executor.SimulatorExecutor(
        time_per_step="day",
        generate_portfolio_metrics=True,
    )

    portfolio_metric_dict, _ = backtest(
        start_time="2019-01-01",
        end_time="2020-08-01",
        strategy=strategy,
        executor=executor_obj,
        benchmark=benchmark,
        account=1_000_000,  # 初始资金 100 万
        exchange_kwargs={
            "freq": "day",
            "limit_threshold": 0.095,  # 模拟 A 股 10% 涨跌停不可成交
            "deal_price": "close",
            "open_cost": 0.0005,       # 买入成本万分之五
            "close_cost": 0.0015,      # 卖出成本千分之一点五（含印花税）
            "min_cost": 5,             # 最低佣金 5 元
        },
    )

    report_normal, _ = portfolio_metric_dict["1day"]
    excess_no_cost = report_normal["return"] - report_normal["bench"]
    excess_with_cost = report_normal["return"] - report_normal["bench"] - report_normal["cost"]

    print("\n--- 相对沪深 300 基准：扣费前超额收益（Excess Return Without Cost） ---")
    print(risk_analysis(excess_no_cost))

    print("\n--- 相对沪深 300 基准：扣费后超额收益（Excess Return With Cost） ---")
    print(risk_analysis(excess_with_cost))

    print(f"\n日均单边换手率: {report_normal['turnover'].mean():.2%}")
    print("提示：对比上面的【扣费前】与【扣费后】超额收益，感受 n_drop=5 控换手的效果！")


if __name__ == "__main__":
    main()
