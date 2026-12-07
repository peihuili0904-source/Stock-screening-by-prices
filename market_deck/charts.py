"""차트 생성 (PNG). 한국식 색상: 상승 빨강, 하락 파랑."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

plt.rcParams.update({"font.family": "NanumGothic", "axes.unicode_minus": False, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})
UP, DOWN, LINE, ACC, GREY = "#D7263D", "#1F5FBF", "#1B2A41", "#E07A1F", "#8A94A6"


def _fmt(v, kind):
    return f"{v:+.0f}bp" if kind == "bp" else f"{v:+.1f}%"


def price_grid(df, names, kind, table, path, ncol=4):
    n = len(names)
    nrow = math.ceil(n / ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(ncol * 3.2, nrow * 2.2), squeeze=False)
    for ax, name in zip(axes.flat, names):
        s = df[name].dropna()
        s = s[s.index >= s.index[-1] - pd.DateOffset(years=1)]
        ax.plot(s.index, s.values, color=LINE, lw=1.3)
        ax.fill_between(s.index, s.values, s.min(), color=LINE, alpha=0.06)
        ytd = table.loc[name, "YTD"]
        col = GREY if ytd is None or pd.isna(ytd) else (UP if ytd > 0 else DOWN)
        unit = "%" if kind[name] == "bp" else ""
        ax.set_title(f"{name}  {s.iloc[-1]:,.2f}{unit}", loc="left", fontsize=10, fontweight="bold")
        if ytd is not None and not pd.isna(ytd):
            ax.text(1, 1.02, f"YTD {_fmt(ytd, kind[name])}", transform=ax.transAxes, ha="right",
                    va="bottom", color=col, fontsize=9, fontweight="bold")
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%y.%m"))
        ax.tick_params(labelsize=7.5)
        ax.grid(axis="y", color="#E5E8EE", lw=0.6)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def valuation_grid(data, path, ncol=3, sample=False):
    names = [k for k, (e, p) in data.items() if e is not None or p is not None]
    if not names:
        return False
    nrow = math.ceil(len(names) / ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(ncol * 4.2, nrow * 2.8), squeeze=False)
    for ax, name in zip(axes.flat, names):
        eps, per = data[name]
        end = max(x.index[-1] for x in (eps, per) if x is not None)
        start = end - pd.DateOffset(years=1)
        title = name
        if eps is not None:
            e = eps[eps.index >= start]
            ax.plot(e.index, e.values, color=LINE, lw=1.6, label="12M 선행 EPS (좌)")
            chg = (e.iloc[-1] / e.iloc[0] - 1) * 100
            title += f"   EPS {e.iloc[-1]:,.1f} (1Y {chg:+.1f}%)"
        ax.set_ylabel("EPS", fontsize=8)
        if per is not None:
            ax2 = ax.twinx()
            ax2.spines["top"].set_visible(False)
            m, sd = per.mean(), per.std()
            p = per[per.index >= start]
            ax2.axhspan(m - sd, m + sd, color=ACC, alpha=0.08)
            ax2.axhline(m, color=ACC, lw=0.8, ls="--")
            ax2.plot(p.index, p.values, color=ACC, lw=1.6, label="12M 선행 PER (우)")
            yrs = (per.index[-1] - per.index[0]).days / 365
            ax2.text(p.index[0], m, f" 평균 {m:.1f}x ({yrs:.0f}Y, 음영 ±1σ)", color=ACC, fontsize=7, va="bottom")
            ax2.set_ylabel("PER (x)", fontsize=8, color=ACC)
            ax2.tick_params(labelsize=7.5, colors=ACC)
            title += f"   PER {p.iloc[-1]:.1f}x"
        ax.set_title(title, loc="left", fontsize=9.5, fontweight="bold")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%y.%m"))
        ax.tick_params(labelsize=7.5)
        ax.grid(axis="y", color="#E5E8EE", lw=0.6)
    for ax in list(axes.flat)[len(names):]:
        ax.axis("off")
    h = [plt.Line2D([], [], color=LINE, lw=2), plt.Line2D([], [], color=ACC, lw=2)]
    fig.legend(h, ["12M 선행 EPS (좌축)", "12M 선행 PER (우축)"], loc="upper right", ncol=2, frameon=False)
    if sample:
        fig.text(0.5, 0.5, "SAMPLE DATA (형식 확인용)", fontsize=40, color="grey", alpha=0.25,
                 ha="center", va="center", rotation=20)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return True
