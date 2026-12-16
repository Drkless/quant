# 量化投资与工程入门学习笔记

本仓库基于 `backtesting.py` 搭建，记录从 0 入门量化交易的学习笔记、实战策略脚本、前沿开源项目地图，以及 12 个月业余学习与实践路线图。

---

## 0. 换一台电脑后如何快速跑通（3 分钟上手）

### 1) 克隆本仓库并创建独立 Python 环境
```powershell
git clone https://github.com/Drkless/quant.git
cd quant

# 创建虚拟环境（推荐 Python 3.11+）
python -m venv .venv

# 安装最小核心依赖
.\.venv\Scripts\pip.exe install numpy pandas bokeh
```

### 2) 运行第一个双均线回测策略
```powershell
.\.venv\Scripts\python.exe my_first_strategy.py
```
运行后会输出 `GOOG` 历史行情预览和回测统计报告，并在根目录生成交互式图表 `my_first_strategy_report.html`（直接用浏览器打开即可查看每根 K 线和买卖点）。
> 如希望运行完自动弹出浏览器，把 `my_first_strategy.py` 中的 `open_browser=False` 改为 `open_browser=True`。

### 3) 按需拉取 3 个进阶参考开源项目（轻量浅克隆）
为了保持本仓库体积轻巧，`reference_projects/` 目录已在 `.gitignore` 中忽略。需要阅读源码时，在仓库根目录执行：
```powershell
mkdir reference_projects
git clone --depth 1 https://github.com/nautechsystems/nautilus_trader.git reference_projects/nautilus_trader
git clone --depth 1 https://github.com/microsoft/qlib.git reference_projects/qlib
git clone --depth 1 https://github.com/microsoft/RD-Agent.git reference_projects/RD-Agent
```

---

## 一、0 基础量化入门五步路线

以**“尽快跑通第一个策略、用量化场景倒推学习”**为核心原则：

1. **Python 最小够用语法（1~2 周）**：变量、列表 `list`、字典 `dict`、`if/elif/else`、`for` 循环、函数 `def`、基础类与继承 `class`。
2. **量化数据处理核心（2~3 周）**：`pandas`（读取行情、`DataFrame` 日期切片、`pct_change()`、`rolling().mean()`、`shift(1)`）+ `numpy` + 可视化（`bokeh` / `matplotlib`）。
3. **金融与回测核心概念（穿插学习）**：OHLCV、前复权/后复权、手续费/滑点、评价指标（年化收益、最大回撤、夏普比率、胜率、获利因子）、两大天坑（**未来函数**、**过拟合**）。
4. **现成框架跑通经典策略（1~2 周）**：双均线交叉、均值回归、趋势突破，学会看懂绩效报告与买卖点图表。
5. **真实数据与模拟盘进阶**：接入免费行情（A 股用 `akshare` / `baostock` 或聚宽/QMT，美股/ETF 用 `yfinance`），先模拟盘跑 1~3 个月，再考虑小资金实盘。

---

## 二、第一个策略代码拆解与量化名词速查

对应代码文件：`my_first_strategy.py`

### 1. Python 策略类 `SmaCross(Strategy)` 逐块拆解
- **`class SmaCross(Strategy):`**：继承父类 `Strategy`（类似 Java/JS 的 `extends`）。父类已封装记账、撮合、手续费、持仓管理与防未来函数机制，子类只需实现两个生命周期方法。Python 使用**冒号 `:` + 4 格缩进**表示代码块，无需 `{}`。
- **类属性（策略参数）**：`n1 = 10`、`n2 = 20` 写在类体顶部，便于后续参数优化批量替换。
- **`self` 的含义**：等价于 Java/JS/C++ 的 `this`，代表当前策略实例。Python 规定类方法的第一个参数必须显式写 `self`。`self.data`、`self.I()`、`self.buy()`、`self.sell()`、`self.position` 均继承自父类；在 `init` 中通过 `self.sma_fast = ...` 动态挂载属性后，即可在 `next` 中随时读取。
- **`self.I(SMA, close, self.n1)`**：
  - 将 `SMA` 函数本身作为参数传入（不加括号），由框架内部调用 `SMA(close, 10)`。
  - 框架会顺便完成两件事：**自动注册到交互式图表** + **按当前回测时间点截断数据（防止偷看未来价格）**。
- **`next(self)` 与 `crossover`**：
  - 回测引擎按时间顺序逐日调用 `next(self)`。
  - Python 负索引 `[-1]` 表示当天、`[-2]` 表示前一天。
  - `crossover(A, B)` 底层即判断：`昨天 A <= B` 且 `今天 A > B`（向上穿过/金叉）。
- **`if __name__ == "__main__":`**：Python 程序主入口，仅直接运行该脚本时执行。

### 2. 量化核心名词与首次回测指标解读（GOOG 2004–2013）

| 名词 / 指标 | 本次示例结果 | 核心含义与关注点 |
| :--- | :---: | :--- |
| **OHLCV** | Open/High/Low/Close/Volume | K 线标准五要素：开盘价、最高价、最低价、收盘价、成交量。 |
| **SMA** | 10日 / 20日均线 | 简单移动平均线（Simple Moving Average），衡量短期与中期趋势。 |
| **金叉 / 死叉** | `crossover` | 快线上穿慢线为金叉（看涨）；快线下穿慢线为死叉（看跌）。 |
| **做多 / 做空** | `buy()` / `sell()` | `backtesting.py` 中 `sell()` 默认平多并反手做空；若只做多，死叉应改为 `self.position.close()`。 |
| **`Return [%]`** | `+462.64%` | 策略总收益率（\$10,000 → \$56,263.52）。 |
| **`Buy & Hold Return [%]`** | `+607.37%` | **买入并持有基准收益**。本例虽赚了 462%，但仍跑输一直持有不动，说明评价策略必须看基准。 |
| **`Commissions [$]`** | `\$10,563.95` | 93 笔交易累计手续费（千分之二费率），交易成本对收益影响极大。 |
| **`Max. Drawdown [%]`** | `-33.93%`（830 天） | **最大回撤**：资金从历史最高点跌到最低点的最大幅度，直接决定实盘心态能否拿住。 |
| **`Sharpe Ratio`** | `0.60` | **夏普比率**：单位风险换取的超额收益（通常 `> 1` 较好，`> 2` 优秀）。 |
| **`Win Rate` / `Profit Factor`** | `52.69%` / `1.99` | **胜率**与**获利因子**（总盈利 ÷ 总亏损）。截断亏损、让利润奔跑比单纯追求高胜率更重要。 |

### 3. 练手小实验
把 `my_first_strategy.py` 中的 `self.sell()` 改为 `self.position.close()`（改为贴近 A 股的“只做多、死叉平仓空仓等待”模式），重新运行对比收益率、手续费与最大回撤的变化。

---

## 三、2025–2026 前沿开源量化项目地图

当前开源量化主要沿 **Rust 高性能引擎**、**AI/ML 因子建模** 与 **LLM 智能体自动投研** 三条主线演进：

| 方向 | 推荐项目 | 技术栈 | 核心特点与定位 |
| :--- | :--- | :--- | :--- |
| **高性能实盘与回测引擎** | [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | Rust + Python | 工业级事件驱动平台，主打**回测与实盘代码零修改**，支持多资产/多交易所。 |
| **高频与盘口微结构** | [HftBacktest](https://github.com/nkaz001/hftbacktest) | Rust + Python/Numba | 专注高频与做市回测，精确模拟订单簿（Order Book）排队与网络延迟。 |
| **AI 多因子研究平台** | [Microsoft Qlib](https://github.com/microsoft/qlib) | Python + PyTorch/LightGBM | 微软出品的 AI 量化基础设施，覆盖数据、Alpha158/360 因子、ML/DL 模型到组合优化。 |
| **LLM 自动因子研发** | [Microsoft RD-Agent](https://github.com/microsoft/RD-Agent) | Python + LLM + Qlib | 自动提出假设 → 写因子代码 → 回测打分 → 迭代优化，将大模型接入确定性回测闭环。 |
| **LLM 多智能体投研** | [TradingAgents](https://github.com/TauricResearch/TradingAgents) / [AI Hedge Fund](https://github.com/virattt/ai-hedge-fund) | Python + LangGraph | 模拟多角色分析师辩论与风控决策，适合探索非结构化信息（新闻/财报）投研工作流。 |
| **现代数据与终端** | [OpenBB](https://github.com/OpenBB-finance/OpenBB) | Python + FastAPI + TS | 统一聚合多源金融数据 API，易于对接 AI Agent。 |
| **细分实盘生态** | [vn.py](https://github.com/vnpy/vnpy) / [Freqtrade](https://github.com/freqtrade/freqtrade) | Python (+ C++) | `vn.py` 适合国内期货/股票实盘；`Freqtrade`（含 FreqAI）适合加密货币自动化交易。 |

### 未来三层协同架构认知
```text
[上层：LLM / Agent]       读研报、解析新闻财报、提假设并生成候选因子代码   (RD-Agent)
          ↓
[中层：数据与 AI 建模]      特征工程、统计/ML 建模、防过拟合、组合优化       (Qlib)
          ↓
[底层：高性能确定性引擎]    事件驱动回测、风控核对、低延迟实盘路由执行       (NautilusTrader)
```

---

## 四、个人背景盘点与 12 个月“进可跳槽、退可稳健管钱”行动计划

### 1. 个人牌面与定位（清晰认知）
- **教育背景**：985 理工科硕士 + 211 理工科本科（学历完全够过金融、券商、公募、量化私募绝大多数初筛）。
- **当前履历**：银行数据中心（偏运维方向），了解过 Java，目前年薪 **30w+**。
- **核心优势**：
  - 金融机构数据中心运维背景自带 **Linux / 网络 / 数据库 / 高可用容灾 / 监控告警 / 金融级稳定性**基因，这恰恰是量化实盘基础设施最看重的能力。
  - 已有 30w+ 稳固底盘，容错率高——**绝不裸辞**，跳槽锚定 **45w~60w+** 或明显更好的成长平台。
- **需要避开的硬卷坑**：
  - **不硬卷一线私募“纯量化研究员”**：1 年业余时间很难卷赢清北复交/海外名校专门发论文、打竞赛、有多年多因子实习的硕博，且起薪未必拉开优势。
  - **不硬卷“超低延迟 C++ 核心开发”**：1 年下班时间很难卷赢多年深耕 C++ 和内核旁路的系统开发老手。

### 2. 核心策略定位（一鱼两吃）
- **职业切入点（将银行数据中心运维优势平移并升级）**：
  - **首选（涨薪概率最高，目标 45w~70w+）**：**量化交易运维 / 实盘基础设施工程师（Quant SRE / Trading Infra）**——将银行数据中心的 Linux、网络、数据库、高可用与监控告警经验，叠加 Python 自动化和量化交易业务/风控认知，在量化私募、外资自营、券商自营中非常稀缺。
  - **次选（偏开发与数据，退路广）**：**量化数据工程师 / 投研平台开发（Python Quant Dev）**——负责行情/另类数据管道、回测平台与 AI 投研工程化，量化私募、公募/券商金融科技部、头部金融数据公司及大厂数据工程均可投递。
- **个人投资策略定位（退路与长期复利）**：
  - 不盲追高频或黑盒深度学习，主攻**中低频、逻辑透明、低换手**策略（如 **A 股/跨境宽基 ETF 动量轮动 + 均线风控**、大类资产配置、CTA 趋势跟踪）。
  - 结合 30w+ 年薪的储蓄能力，目标不是一年翻倍的赌博，而是用纪律长期争取 **年化 10%~20%、最大回撤控制在 10%~15%** 的稳健复利。

### 3. 分季度执行节奏（业余时间：工作日 1.5~2 小时 + 周末半天）

1. **Q1（1~3 月）：Python 量化基本功 + 第一个真实策略验证**
   - 吃透 Python + `pandas` / `numpy` + 回测防坑（复权、未来函数、样本外测试）。
   - 用 `akshare` 接入真实 A 股/ETF 数据，或在聚宽/QMT 上验证 2~3 个中低频轮动/趋势策略，开启**模拟盘**跟踪。
2. **Q2（4~6 月）：打造个人量化数据管道与自动化监控平台（核心工程作品）**
   - 学习 `Polars` + `DuckDB` / `ClickHouse` / `Parquet` 搭建本地金融时序库。
   - 使用 Docker、定时调度、日志与 Prometheus/Grafana + 飞书/微信通知，把个人策略改造成**盘后自动拉数 → 清洗入库 → 生成信号 → 风控核对 → 推送日报**的完整系统。
3. **Q3（7~9 月）：进阶技术护城河 + 小资金实盘检验**
   - **路线 A（偏 Quant SRE / 交易基础设施）**：精读 `NautilusTrader` 引擎与风控/对账架构，强化 Linux 内核与低延迟网络调优（绑核、TCP/UDP 组播行情排查）、高可用容灾设计。
   - **路线 B（偏数据 / AI 投研工程）**：实战 `Qlib` 多因子 + LightGBM 流水线，结合 `RD-Agent` 思路实现 LLM 辅助研报解析与自动因子回测。
   - 若前 3~6 个月模拟盘稳定，切入极小仓位（5%~10%）实盘验证滑点与执行纪律。
4. **Q4（10~12 月）：作品集沉淀 + 目标岗位冲刺**
   - 整理开源作品集与系统架构文档（严格使用公开市场数据，不涉银行内部敏感数据）。
   - 重点投递中大型量化私募（Quant SRE / 交易运维 / 数据工程）、券商自营与金工 IT、公募基金量化科技部；哪怕市场周期不好暂时不跳，也保住了 30w+ 稳定底盘，并沉淀出一套跑过半年以上实盘检验的个人自动化投资体系。
