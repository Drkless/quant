"""练习 07 | 跌得多的股票里，优先选波动小的，会更好吗？

实战程序已经能跑。这里单独练习如何给股票打分，不用写回测。
运行 .\.venv\Scripts\python.exe -X utf8 practice_07.py
"""
import pandas as pd


def my_score(reversal, stability):
    """两个 Series 的索引都是股票代码，每个数是当天的排名分，越高越好。
    reversal 越高，过去 5 日涨幅越低。stability 越高，过去 20 日波动越小。
    返回同索引的 Series，每只股票一个综合分。分数只用于排序，不代表收益率。

    TODO 1 两项各占一半。A 的两项是 1 和 0.25，综合分应为 0.625。
    提示：两个 Series 可以直接相加，然后除以 2。
    """
    score = (reversal + stability) / 2
    return score



def pick(score):
    """输入当天的综合分 Series，返回分数最高的两只股票代码组成的列表。
    TODO 2 例如 B 得 0.875，A 得 0.625，C 得 0.5，应返回 ['B', 'A']。
    提示：用 nlargest(2) 取前两名，再用 .index.tolist() 获取代码。
    """
    return score.nlargest(2).index.tolist()


def reference_score(reversal, stability):
    return (reversal + stability) / 2


if __name__ == "__main__":
    r = pd.Series(dict(A=1., B=.75, C=.25, D=.5))
    s = pd.Series(dict(A=.25, B=1., C=.75, D=.5))
    print(pd.DataFrame({"反转分": r, "稳定分": s}))
    score = my_score(r, s)
    if score is None:
        print("先做 TODO 1。想先看真实行情结果，直接运行 strategy_lab.py。")
    else:
        pd.testing.assert_series_equal(score, reference_score(r, s), check_names=False)
        print("综合分通过", score.to_dict())
        stocks = pick(score)
        if stocks is None:
            print("接下来做 TODO 2。")
        else:
            assert stocks == ["B", "A"], stocks
            print("通过！在 strategy_lab.py 把 reference_score 换成 my_score 就能试自己的打分。")
