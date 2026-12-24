# 量化投资与工程入门学习笔记

先看结果 → [实战 01 和练习 07 · 选股规则与调仓频率](STRATEGY_LAB.md)

练习 05 复习入口：[用同一天的十只股票手算 Rank IC 和分组收益，再对照代码复盘全年结果](PRACTICE_05_NOTES.md)。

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

### 3) 按需拉取进阶参考开源项目（轻量浅克隆）
为了保持本仓库体积轻巧，`reference_projects/` 目录已在 `.gitignore` 中忽略。主攻策略与因子研究时，优先拉取 `qlib` 与 `RD-Agent`：
```powershell
mkdir reference_projects
git clone --depth 1 https://github.com/microsoft/qlib.git reference_projects/qlib
git clone --depth 1 https://github.com/microsoft/RD-Agent.git reference_projects/RD-Agent
# 可选（后续了解实盘引擎架构时再看）
# git clone --depth 1 https://github.com/nautechsystems/nautilus_trader.git reference_projects/nautilus_trader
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

## 四、个人定位与 12 个月“锁死下限、搏高上限”策略研究路线图

### 1. 个人牌面与核心定位
- **教育背景**：985 理工科硕士 + 211 理工科本科（学历满足量化私募、公募、券商金工等投研岗初筛门槛）。
- **现状与底盘**：银行数据中心 30w+ 年薪——这是稳固的**下限保障**，带来极高的试错容错率。
- **明确取舍**：
  - **不做 SRE / 交易运维**：不把业余时间花在 Linux 低延迟调优、监控告警、容灾部署等运维延伸方向。
  - **不停留在玩具回测**：`backtesting.py` 仅作为前 1~2 周的热身工具，尽快从单标的均线择时过渡到**全市场多标的横截面研究**。
  - **主攻高上限方向（量化策略 / 算法研究）**：利用现有下限保障，走“不裸辞 + 非对称博弈”路线——全力攻克统计建模、多因子挖掘、机器学习与 AI 辅助投研，争取摸到高上限（进机构做策略研究拿业绩提成，或用真正经得起检验的 Alpha 放大个人投资复利）。

### 2. AI 时代的研究核心认知
- **AI 拉低了写代码的门槛，但抬高了判断力的门槛**：借助 AI 可以快速生成数据脚本、因子代码和模型训练框架，因此“会调包跑回测”本身不再稀缺。
- **真正值钱的核心壁垒**：
  1. **严苛的防坑与证伪能力**：一眼识破未来函数、幸存者偏差、复权陷阱、数据泄露和多重检验过拟合。
  2. **工业级横截面研究范式**：理解并落地因子预处理（去极值/标准化/中性化）、IC/RankIC/ICIR、分层单调性、换手与冲击成本评估。
  3. **可验证的外部背书（Track Record）**：竞赛成绩、机构级深度研究报告、扣费后的样本外模拟盘/实盘曲线。

### 3. 分季度执行节奏（业余时间：工作日 1.5~2 小时 + 周末半天）

1. **Q1（1~3 月）：数据与向量化基本功 + 走出单标的玩具回测**
   - 吃透 Python + `pandas` / `numpy` 向量化计算（完成 `practice_01.py` 等核心手写练习）。
   - 用 `akshare` / `baostock` 等接入真实 A 股/ETF/期货日频数据，亲手踩实并解决**前/后复权、幸存者偏差（退市股）、涨跌停/停牌不可交易、T+1、手续费与滑点**。
   - 快速从 `backtesting.py` 单标的择时毕业，开始搭建多标的数据面板（日期 × 标的）。
2. **Q2（4~6 月）：切入工业级多因子研究范式（核心分水岭）**
   - 系统掌握横截面多因子研究流程：量价/动量/波动率/流动性/基本面因子构造 → 去极值、标准化、行业与市值中性化 → **IC / RankIC / ICIR、分组分层回测、多空收益与换手率分析**。
   - 深入使用 `Microsoft Qlib`（或自建极简横截面评估框架），结合 AI 提升因子实现效率，把主要精力放在**经济学/市场博弈逻辑分析与因子失效归因**上。
3. **Q3（7~9 月）：机器学习多因子合成 + AI 辅助挖掘与证伪**
   - 实战面板数据下的 **Ridge / LightGBM / 简单神经网络** 因子合成，严格落实**滚动窗口训练（Walk-Forward）**以杜绝时序泄露。
   - 学习基础组合优化与风险约束（控制行业/市值/风格暴露与换手率）。
   - 结合 `RD-Agent` / LLM 思路尝试自动生成因子假设，但用严格的样本外检验与统计显著性标准筛选真 Alpha，过滤 AI 制造的过拟合。
   - 开启个人中低频策略的**模拟盘**（或极小仓位实盘）持续跟踪，记录真实滑点与执行偏差。
4. **Q4（10~12 月）：打造圈内认可的硬核背书与作品集**
   - **竞赛/平台实绩**：主攻 **WorldQuant BRAIN**（按实盘标准检验因子，量化圈认可度高且有顾问/津贴通道）或高质量金融量化竞赛（如 Kaggle 金融赛 / 头部私募挑战赛）。
   - **研究作品集**：沉淀 2~3 份结构严谨、代码可复现、含完整样本外验证与归因分析的机构级深度研究报告（严格使用公开市场数据）。
   - **实盘验证**：积累半年以上的模拟盘/小资金实盘业绩曲线，作为进可冲刺投研岗位、退可长期稳健复利的硬通货。
