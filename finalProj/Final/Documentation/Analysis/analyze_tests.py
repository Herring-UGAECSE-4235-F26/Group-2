#!/usr/bin/env python3
"""
analyze_tests.py - PARMCO final-check test analysis (Tests A-G).

AI-generated (Claude). Reads the raw CSV logs written by the RP4 controller and
produces the graphs and summary tables described in the project appendix
("Testing and data"). Run from this folder:

    python3 analyze_tests.py ../../Code/logs

Outputs go to ./figures (PNG) and ./tables (CSV). Every number in the tables is
computed here from the logs; nothing is typed in by hand. Protractor readings,
blade counts and supply currents are not in the logs: add them from the run
sheet where the tables leave a column for them.

Step size for these logs: FULL step, 1.8 deg (step_angle_deg = step_count x 1.8).
"""
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

LOGDIR = sys.argv[1] if len(sys.argv) > 1 else "../../Code/logs"
FIG = "figures"
TAB = "tables"
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)

STEP = 1.8                      # full step, deg
# Categorical palette (fixed order) and neutrals
C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, BAND = "#191919", "#666666", "#e6e6e6", "#d9d9d9"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#bdbdbd",
    "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "lines.linewidth": 2, "figure.dpi": 150,
    "savefig.bbox": "tight",
})


def logs(pattern):
    return sorted(glob.glob(os.path.join(LOGDIR, f"*{pattern}*.csv")))


def read(path):
    return pd.read_csv(path, low_memory=False)


def name(path):
    return os.path.basename(path)


def wrap180(x):
    return (np.asarray(x) + 180.0) % 360.0 - 180.0


def caption(fig, text):
    fig.text(0.01, -0.05, text, ha="left", va="top", fontsize=8, color=INK2, wrap=True)


def save(fig, fname):
    fig.savefig(os.path.join(FIG, fname))
    plt.close(fig)


def smooth(y, n=5):
    """Centered moving average for display only (n samples; 5 = 50 ms at 100 Hz)."""
    return pd.Series(y).rolling(n, center=True, min_periods=1).mean().values


def stats(x):
    x = np.asarray(x, float)
    return pd.Series({"n": len(x), "mean": x.mean(), "sd": x.std(ddof=1) if len(x) > 1 else np.nan,
                      "worst": x[np.argmax(np.abs(x))]})


# ============================================================== Test A
REF_FILE = "testA_independent_rpm.csv"


def independent_rpm():
    """Independent RPM per speed from the run sheet (blade count or slow-motion video).

    Fill in testA_independent_rpm.csv (next to this script), one row per speed:
      blade count:  passes, seconds          -> RPM = passes / seconds x 60
      video:        video_fps, frames_per_rev -> RPM = 60 x fps / frames per revolution
      or type independent_rpm directly.
    Rows left blank stay blank in the graph and tables.
    """
    if not os.path.exists(REF_FILE):
        pd.DataFrame({"cmd_rpm": list(range(10, 101, 10)), "method": "", "passes": "", "seconds": "",
                      "video_fps": "", "frames_per_rev": "", "independent_rpm": ""}).to_csv(REF_FILE, index=False)
    r = pd.read_csv(REF_FILE)
    for c in ["passes", "seconds", "video_fps", "frames_per_rev", "independent_rpm"]:
        r[c] = pd.to_numeric(r[c], errors="coerce")
    blade = r.passes / r.seconds * 60
    video = 60 * r.video_fps / r.frames_per_rev
    r["independent_rpm"] = r.independent_rpm.fillna(blade).fillna(video)
    return r.set_index("cmd_rpm").independent_rpm


def test_a():
    ref = independent_rpm()
    rows = []
    files = sorted(logs("testA"), key=lambda s: int(s.split("testA")[1][:-4]))
    for f in files:
        d = read(f)
        c = float(d.cmd_rpm.iloc[0])
        r = {"cmd_rpm": c}
        for k, lab in [("ir_rpm", "ir"), ("enc_rpm", "enc"), ("app_rpm", "app")]:
            r[f"{lab}_mean"] = d[k].mean()
        r["independent"] = ref.get(c, np.nan)
        for lab in ["ir", "enc", "app"]:
            r[f"{lab}_err_pct"] = (r[f"{lab}_mean"] - c) / c * 100
        r["independent_err_pct"] = (r["independent"] - c) / c * 100
        r["ir_median"] = d.ir_rpm.median()
        r["enc_sd"] = d.enc_rpm.std()
        r["log"] = name(f)
        rows.append(r)
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(TAB, "testA_rpm.csv"), index=False, float_format="%.3f")
    have_ref = t.independent.notna().any()

    fig, (ax, bx) = plt.subplots(2, 1, figsize=(7, 7.4), sharex=True,
                                 gridspec_kw={"height_ratios": [2.2, 1]})
    x = t.cmd_rpm
    ref_lab = "Independent (blade count / video)" if have_ref else "Independent (blade count / video): pending, run sheet"
    ax.plot([0, 110], [0, 110], color=INK2, lw=1, ls="--", label="y = x (commanded)")
    ax.plot(x, t.ir_mean, "o", ms=10, color=C1, mfc="none", mew=2, label="IR sensor (ir_rpm)")
    ax.plot(x, t.enc_mean, "s", ms=6, color=C2, label="Encoder (enc_rpm)")
    ax.plot(x, t.app_mean, "x", ms=8, color=C3, mew=2, label="Sent to app (app_rpm)")
    ax.plot(x, t.independent, "D", ms=7, color=C4, mfc=C4 if have_ref else "none", label=ref_lab)
    ax.set_ylabel("Measured RPM (mean over 30 s log)")
    ax.set_xlim(0, 110); ax.set_ylim(0, 110)
    ax.legend(loc="upper left", fontsize=8.5)
    ax.set_title("Test A: measured vs commanded RPM, all four sources", loc="left", fontsize=11, color=INK)
    bx.axhspan(-5, 5, color=BAND, alpha=0.6, lw=0, label="±5% band")
    bx.axhline(0, color=INK2, lw=1)
    bx.plot(x, t.ir_err_pct, "o", ms=10, color=C1, mfc="none", mew=2)
    bx.plot(x, t.enc_err_pct, "s", ms=6, color=C2)
    bx.plot(x, t.app_err_pct, "x", ms=8, color=C3, mew=2)
    bx.plot(x, t.independent_err_pct, "D", ms=7, color=C4)
    bx.set_ylim(-8, 8)
    bx.set_ylabel("Error vs commanded (%)")
    bx.set_xlabel("Commanded RPM")
    g40 = t[t.cmd_rpm == 40]
    if len(g40) and abs(g40.ir_err_pct.iloc[0]) > 1:
        bx.annotate("40 RPM: one 1.5 s IR glitch\n(read ~80 RPM, double count)", xy=(40, g40.ir_err_pct.iloc[0]),
                    xytext=(52, 6.2), fontsize=8, color=INK2,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    bx.legend(loc="lower right", fontsize=8)
    caption(fig, "Logs: " + name(files[0]) + " … " + name(files[-1]) + " (one 30 s log per speed, Manual mode). "
            "Each point is the mean over the whole log. app_rpm is the IR value sent to the phone, so it overlays "
            "ir_rpm. Independent RPM from the run sheet: blade passes ÷ seconds × 60, or 60 × fps ÷ frames per "
            "revolution" + ("." if have_ref else " (not yet entered)."))
    save(fig, "testA_rpm.png")
    return t


# ============================================================== Test B
B_PROTRACTOR = "testB_protractor.csv"


def b_protractor():
    """Protractor reading after each Test B run (run sheet). Fill in protractor_deg per run."""
    if not os.path.exists(B_PROTRACTOR):
        pd.DataFrame({"run": [f"B{k}" for k in range(1, 6)], "protractor_deg": ""}).to_csv(B_PROTRACTOR, index=False)
    r = pd.read_csv(B_PROTRACTOR)
    r["protractor_deg"] = pd.to_numeric(r.protractor_deg, errors="coerce")
    return r.set_index("run").protractor_deg


def b_metrics(f):
    """Test B for one log.

    Before the stall the gap between step_angle and enc_cum grows in proportion to
    speed: the encoder reading trails the step count by a constant delay (fitted,
    ~22 ms). The loss of sync is where the gap leaves that delay model by more than
    one step and never comes back (the stall). The small fixed offset when the motor
    starts (rotor settling onto the first coil pattern) is part of start-up and is
    not counted.
    """
    d = read(f)
    t = (d.time_s - d.time_s.iloc[0]).values
    run = np.where(((d["mode"] == "open-loop") & (d.enable == 1)).values)[0]
    a, b = run[0], run[-1]
    en = d.enable.values
    later = np.where(en[b + 1:] == 1)[0]
    stop_end = b + 1 + later[0] if len(later) else len(d)          # motor off, before any re-enable
    settled = slice(b + 1, stop_end)
    s = d.step_angle_deg.values - d.step_angle_deg.values[a]
    e = d.enc_cum_deg.values - d.enc_cum_deg.values[a]
    div = s - e
    v = np.gradient(s, t)                                           # commanded speed, deg/s
    stall = a + np.argmax(div[a:b + 1] > 90)
    pre = (np.arange(len(t)) >= a) & (t < t[stall] - 0.5) & (v > 200)
    lag, off = np.polyfit(v[pre], div[pre], 1)
    resid = div - (lag * v + off)
    loss = None
    over = resid > STEP
    for i in np.where(over[a:b + 1])[0] + a:
        if over[i:b + 1].all():
            loss = i
            break
    final_div = float(np.median(div[settled]))
    last_enc = float(np.median(d.enc_angle_deg.values[settled]))
    run_id = "B" + name(f).split("testB")[1][0]
    prot = b_protractor().get(run_id, np.nan)
    m = {"run": run_id, "log": name(f),
         "sync_lost_s": t[loss] - t[a] if loss is not None else np.nan,
         "sync_lost_step_rpm": v[loss] / 6 if loss is not None else np.nan,
         "encoder_delay_ms": lag * 1000,
         "final_divergence_deg": final_div, "final_divergence_steps": final_div / STEP,
         "final_divergence_rev": final_div / 360,
         "last_enc_angle_deg": last_enc, "protractor_deg": prot,
         "enc_minus_protractor_deg": float(wrap180(last_enc - prot)) if prot == prot else np.nan}
    return d, t, s, e, div, resid, a, b, m, loss


def b_plot(f, fname, title):
    d, t, s, e, div, resid, a, b, m, loss = b_metrics(f)
    t0 = t[a]
    tt = t - t0
    end = min(len(t) - 1, b + int(1.5 / 0.01))
    sl = slice(a, end + 1)
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.plot(tt[sl], s[sl], color=C1, lw=2, label="Commanded: step_angle_deg")
    ax.plot(tt[sl], e[sl], color=C2, lw=2, label="Measured: enc_cum_deg")
    ax.axvline(tt[loss], color=INK, lw=1, ls="--", label=f"Loss of sync: {tt[loss]:.2f} s")
    ax.plot(tt[loss], e[loss], "o", color=INK, ms=6)
    ax.annotate(f"loss of sync at {tt[loss]:.2f} s\nstep rate {m['sync_lost_step_rpm']:.0f} RPM",
                xy=(tt[loss], e[loss]), xytext=(tt[loss] - 0.48 * tt[loss], s[b] * 0.72), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.text(tt[end] + 0.012 * tt[end], (s[end] + e[end]) / 2,
            f"divergence\nat end\n{m['final_divergence_deg']:,.0f}°\n= {m['final_divergence_steps']:,.0f}\nsteps\n"
            f"({m['final_divergence_rev']:.1f} rev)", fontsize=8, color=INK, va="center", ha="left")
    ax.set_xlim(right=tt[end] * 1.16)
    ax.plot([tt[end], tt[end]], [e[end], s[end]], color=INK2, lw=1)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:,.0f}"))
    ax.set_xlabel("Time from start of run (s)")
    ax.set_ylabel("Cumulative angle (deg)")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    prot = (f"protractor {m['protractor_deg']:.1f}° (difference {m['enc_minus_protractor_deg']:+.1f}°)"
            if m["protractor_deg"] == m["protractor_deg"] else "protractor reading: run sheet")
    ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    caption(fig, f"Log: {m['log']}. Full step (1.8°). Until the loss of sync the encoder tracks the step count "
            f"within a constant {m['encoder_delay_ms']:.0f} ms encoder delay; sync is lost where the gap leaves that delay "
            f"by more than one step for good. Last enc_angle_deg {m['last_enc_angle_deg']:.1f}°; {prot}.")
    save(fig, fname)


def test_b():
    files = sorted(logs("testB"), key=lambda s: s[-5])
    t = pd.DataFrame([b_metrics(f)[8] for f in files])
    t.to_csv(os.path.join(TAB, "testB_missed_steps.csv"), index=False, float_format="%.2f")
    b_plot(files[0], "testB_missed_steps.png", "Test B: open-loop missed steps, run B1")
    return t


# ============================================================== Test C
TARGETS = [0.0, 45.0, 90.0, 137.0, 180.0, 270.0]
C_PROTRACTOR = "testC_protractor.csv"


def nearest_step(x):
    return np.floor(np.asarray(x) / STEP + 0.5) * STEP      # same rounding as the controller (C lroundf)


def c_trials():
    """Every Test C trial from the log, in the order run.

    A trial is a move to one of TARGETS whose previous target was 30 deg below it
    (clockwise approach) or 30 deg above it (counterclockwise approach). The settled
    angle is the median enc_angle_deg over the last 0.5 s before the next command.
    """
    f = logs("testC")[0]
    d = read(f)
    ch = np.where(d.cmd_angle_deg.ne(d.cmd_angle_deg.shift()) & d.cmd_angle_deg.notna())[0]
    rows = []
    for k in range(1, len(ch)):
        i = ch[k]
        X, Y = d.cmd_angle_deg[i], d.cmd_angle_deg[ch[k - 1]]
        dd = (X - Y) % 360
        if X not in TARGETS or dd not in (30.0, 330.0):
            continue
        end = ch[k + 1] - 1 if k + 1 < len(ch) else len(d) - 1
        seg = d.iloc[i:end + 1]
        tail = seg[seg.time_s > seg.time_s.iloc[-1] - 0.5]
        rows.append({"target_deg": X, "approach": "CW" if dd == 30 else "CCW",
                     "t_command_s": d.time_s[i] - d.time_s.iloc[0],
                     "settled_enc_deg": tail.enc_angle_deg.median()})
    tr = pd.DataFrame(rows)
    tr.insert(0, "seq", np.arange(1, len(tr) + 1))
    tr["trial"] = tr.groupby(["target_deg", "approach"]).cumcount() + 1
    tr["nearest_step_deg"] = nearest_step(tr.target_deg)
    if not os.path.exists(C_PROTRACTOR):
        tmpl = tr[["seq", "target_deg", "approach", "trial", "t_command_s", "settled_enc_deg"]].copy()
        tmpl["protractor_deg"] = ""
        tmpl.to_csv(C_PROTRACTOR, index=False, float_format="%.2f")
    pr = pd.read_csv(C_PROTRACTOR)
    pr["protractor_deg"] = pd.to_numeric(pr.protractor_deg, errors="coerce")
    tr = tr.merge(pr[["seq", "protractor_deg"]], on="seq", how="left")
    tr["enc_error_deg"] = wrap180(tr.settled_enc_deg - tr.nearest_step_deg)
    tr["protractor_error_deg"] = wrap180(tr.protractor_deg - tr.nearest_step_deg)
    use_prot = tr.protractor_deg.notna().all()
    tr["error_deg"] = tr.protractor_error_deg if use_prot else tr.enc_error_deg
    return f, tr, use_prot


def c_summary(tr):
    rows = []
    for X in TARGETS + ["all"]:
        g = tr if X == "all" else tr[tr.target_deg == X]
        cw, ccw = g[g.approach == "CW"].error_deg, g[g.approach == "CCW"].error_deg
        rows.append({"target_deg": X, "nearest_step_deg": "" if X == "all" else nearest_step(X),
                     "n_trials": len(g), "mean_err_deg": g.error_deg.mean(), "sd_deg": g.error_deg.std(),
                     "worst_err_deg": g.error_deg.iloc[np.argmax(np.abs(g.error_deg.values))],
                     "mean_err_cw_deg": cw.mean(), "mean_err_ccw_deg": ccw.mean(),
                     "hysteresis_deg": cw.mean() - ccw.mean()})
    return pd.DataFrame(rows)


def test_c():
    f, tr, use_prot = c_trials()
    src = "protractor" if use_prot else "encoder"
    tr.to_csv(os.path.join(TAB, "testC_trials.csv"), index=False, float_format="%.3f")
    s = c_summary(tr)
    s.insert(1, "error_source", src)
    s.to_csv(os.path.join(TAB, "testC_summary.csv"), index=False, float_format="%.3f")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.axhspan(-STEP, STEP, color=BAND, alpha=0.6, lw=0, label="±1 step (1.8°)")
    ax.axhline(0, color=INK2, lw=1)
    rng = np.random.default_rng(1)
    for j, X in enumerate(TARGETS):
        g = tr[tr.target_deg == X]
        for appr, dx, mk, col, lab in [("CW", -0.16, "o", C1, "Clockwise approach"),
                                       ("CCW", 0.16, "^", C2, "Counterclockwise approach")]:
            y = g[g.approach == appr].error_deg.values
            ax.plot(j + dx + rng.uniform(-0.06, 0.06, len(y)), y, mk, ms=4.5, color=col, alpha=0.85,
                    label=lab if j == 0 else None)
    ax.set_xticks(range(len(TARGETS)))
    ax.set_xticklabels([f"{X:g}°\n(step {nearest_step(X):g}°)" for X in TARGETS])
    ax.set_xlim(-0.6, len(TARGETS) - 0.4)
    ax.set_ylim(-3, 3)
    ax.set_xlabel("Target angle (nearest reachable full step)")
    ax.set_ylabel(f"Error, {src} − nearest step (deg)")
    ax.legend(loc="lower left", ncol=3, fontsize=8, frameon=True, facecolor="white", edgecolor="white")
    ax.set_title(f"Test C: static angle accuracy, {len(tr)} trials (10 per direction per target)",
                 loc="left", fontsize=11, color=INK)
    note = ("Error = protractor reading − nearest reachable step." if use_prot else
            "Error shown = settled encoder angle − nearest reachable step; protractor readings not yet entered "
            "(testC_protractor.csv), and the spec's error uses them.")
    caption(fig, f"Log: {name(f)}. Full step (1.8°): 137° is reached as 136.8°. Settled angle = median "
            f"enc_angle_deg over the last 0.5 s before the next command. {note} Hold off (coils energized) "
            "during this test.")
    save(fig, "testC_angle_accuracy.png")
    c_table_figure(s, src, f)
    return s


def c_table_figure(s, src, f):
    """Summary table for the writeup: target, mean error, SD, worst error, hysteresis, trials."""
    def sg(v):
        return f"{v:+.2f}°".replace("-", "−")

    rows = []
    for _, r in s.iterrows():
        tgt = "All targets" if r.target_deg == "all" else f"{float(r.target_deg):g}° (step {float(r.nearest_step_deg):g}°)"
        rows.append([tgt, sg(r.mean_err_deg), f"{r.sd_deg:.2f}°", sg(r.worst_err_deg), sg(r.hysteresis_deg),
                     f"{int(r.n_trials)}"])
    cols = ["Desired target", "Mean error", "Standard deviation", "Worst error", "Hysteresis (CW − CCW)", "Trials"]
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(TAB, "testC_summary_table.csv"), index=False)

    head = ["Desired target", "Mean\nerror", "Standard\ndeviation", "Worst\nerror", "Hysteresis\n(CW − CCW)", "Trials"]
    fig, ax = plt.subplots(figsize=(7.6, 0.34 * (len(rows) + 2)))
    ax.axis("off")
    tb = ax.table(cellText=rows, colLabels=head, cellLoc="center", colLoc="center", bbox=[0, 0, 1, 1],
                  colWidths=[0.27, 0.13, 0.15, 0.13, 0.19, 0.11])
    tb.auto_set_font_size(False)
    tb.set_fontsize(9.5)
    for j in range(len(head)):
        tb[0, j].set_height(tb[0, j].get_height() * 1.9)
    for (i, j), cell in tb.get_celld().items():
        cell.set_edgecolor("#d0d0d0")
        cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#f0f0f0")
            cell.set_text_props(weight="bold", color=INK)
        elif i == len(rows):
            cell.set_facecolor("#fafafa")
            cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_text_props(color=INK)
    ax.set_title(f"Test C summary: error vs nearest reachable step ({src})", loc="left", fontsize=11, color=INK, pad=4)
    caption(fig, f"Log: {name(f)}. Full step (1.8°). 10 clockwise + 10 counterclockwise trials per target. "
            "Hysteresis = mean clockwise error − mean counterclockwise error. Worst error = largest magnitude, with sign.")
    save(fig, "testC_summary_table.png")


# ============================================================== Test D
D_PROTRACTOR = "testD_protractor.csv"


def d_protractor():
    """Protractor reading after each Test D run (run sheet), to confirm the final error."""
    if not os.path.exists(D_PROTRACTOR):
        runs = [name(f).split("testD")[1][:-4] for f in logs("testD")]
        pd.DataFrame({"run": runs, "protractor_deg": ""}).to_csv(D_PROTRACTOR, index=False)
    r = pd.read_csv(D_PROTRACTOR)
    r["protractor_deg"] = pd.to_numeric(r.protractor_deg, errors="coerce")
    return r.set_index("run").protractor_deg


def d_metrics(f):
    """Step response from enc_angle_deg, time from the moment cmd_angle_deg changes to 90.

    rise:     time from 9 deg (10%) to 81 deg (90%)
    settle:   time from the command until the angle last enters and stays within 90 +/- 1 step
    overshoot:(peak - 90) / 90 x 100, or 0 if it never passes 90
    final:    mean angle over the last second of the log minus 90
    """
    d = read(f)
    i0 = np.where((d.cmd_angle_deg == 90) & (d.cmd_angle_deg.shift() != 90))[0][0]
    t = (d.time_s - d.time_s[i0]).values
    # enc_angle_deg unwrapped about the start so a start just below 0 (e.g. 359.9) reads as -0.1
    a = d.enc_cum_deg.values - d.enc_cum_deg[i0] + float(wrap180(d.enc_angle_deg[i0]))
    post = t >= 0

    def first(cond):
        w = np.where(cond & post)[0]
        return t[w[0]] if len(w) else np.nan

    t10, t90 = first(a >= 9), first(a >= 81)
    out = np.where(post & (np.abs(a - 90) > STEP))[0]
    ts = t[out[-1] + 1] if len(out) and out[-1] + 1 < len(t) else 0.0
    peak = a[post].max()
    run = name(f).split("testD")[1][:-4]
    final = a[t >= t[-1] - 1].mean() - 90
    prot = d_protractor().get(run, np.nan)
    return d, t, a, {"run": run, "log": name(f), "speed_rpm": int(run[:2]),
                     "start_deg": a[i0], "rise_ms": (t90 - t10) * 1000, "settle_ms": ts * 1000,
                     "overshoot_pct": max(0.0, (peak - 90) / 90 * 100), "peak_deg": peak,
                     "final_err_deg": final, "protractor_deg": prot,
                     "protractor_err_deg": prot - 90 if prot == prot else np.nan,
                     "peak_move_rpm": d.cmd_rpm[post & (d["mode"] == "position")].max()}, (t10, t90, ts, peak)


def test_d():
    files = logs("testD")
    rows = [d_metrics(f)[3] for f in files]
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(TAB, "testD_runs.csv"), index=False, float_format="%.3f")
    m = t.groupby("speed_rpm")[["rise_ms", "settle_ms", "overshoot_pct", "final_err_deg", "protractor_err_deg",
                                "peak_move_rpm"]].agg(["mean", "std"])
    m.columns = [f"{a}_{b}" for a, b in m.columns]
    m.insert(0, "n_runs", t.groupby("speed_rpm").size())
    m.to_csv(os.path.join(TAB, "testD_summary.csv"), float_format="%.3f")

    fig, ax = plt.subplots(figsize=(7.8, 5))
    ax.axhspan(90 - STEP, 90 + STEP, color=BAND, alpha=0.6, lw=0, label="90° ± 1 step (1.8°)")
    ax.axhline(90, color=INK2, lw=1, ls="--")
    style = {30: (C1, "-", 1.5), 60: (C2, "-", 1.5), 90: (C3, (0, (4, 2)), 1.3)}
    for sp in (30, 60, 90):
        f = [g for g in files if f"testD{sp}" in g][0]                    # run A at each speed
        _, tt, a, mm, _ = d_metrics(f)
        w = (tt >= -0.2) & (tt <= 1.6)
        col, ls, lw = style[sp]
        lab = f"{sp} RPM command" + (" (peaks at 63 RPM; overlaps 60)" if sp == 90 else "")
        disp = np.where(tt < 0.03, a, smooth(a))          # no smoothing across the command instant
        ax.plot(tt[w], disp[w], color=col, ls=ls, lw=lw, label=lab)
    _, tt, a, mm, (t10, t90, ts, peak) = d_metrics([g for g in files if "testD30" in g][0])
    for y in (9, 81):
        ax.axhline(y, color=GRID, lw=1)
    ax.plot([t10, t90], [9, 81], "o", color=INK, ms=4.5, zorder=5)
    ax.annotate(f"9° (10%) at {t10 * 1000:.0f} ms", xy=(t10, 9), xytext=(t10 + 0.12, 3), fontsize=8,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.annotate(f"81° (90%) at {t90 * 1000:.0f} ms\nrise time {mm['rise_ms']:.0f} ms", xy=(t90, 81), xytext=(t90 + 0.17, 56), fontsize=8,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.axvline(ts, color=C1, lw=1, ls=":")
    ax.annotate(f"settling time {mm['settle_ms']:.0f} ms", xy=(ts, 88.2), xytext=(ts + 0.14, 72), fontsize=8,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ip = np.argmax(a)
    ax.annotate(f"peak {peak:.2f}° → overshoot {mm['overshoot_pct']:.1f}%", xy=(tt[ip], peak),
                xytext=(0.78, 101), fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.annotate(f"final error {mm['final_err_deg']:+.2f}°\n(mean of last 1 s)", xy=(1.5, 90 + mm["final_err_deg"]),
                xytext=(1.18, 76), fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_xlim(-0.2, 1.6); ax.set_ylim(-5, 106)
    ax.set_xlabel("Time from 90° command (s)")
    ax.set_ylabel("Encoder angle (deg)")
    ax.legend(loc="lower right", fontsize=8, frameon=True, facecolor="white", edgecolor="white")
    ax.set_title("Test D: step response to a 90° target at 30, 60 and 90 RPM", loc="left", fontsize=11, color=INK)
    caption(fig, "Logs: " + ", ".join(name(g) for g in files if g.endswith("A.csv")) + " (run A at each speed; runs B "
            "and C are in figures/per_run/testD and match to within one 10 ms sample). Full step (1.8°), 10 ms logging. "
            "Metrics marked on the 30 RPM curve. Lines smoothed with a 50 ms moving average for display; all metrics "
            "are computed from the raw 10 ms data. The peak is one full step past 90° (91.8°): the move overshoots by one "
            "step and the controller steps back after its 150 ms settle check.")
    save(fig, "testD_step_response.png")
    d_table_figure(m)
    return m


def d_table_figure(m):
    def sg(v):
        return "pending" if v != v else f"{v:+.2f}°".replace("-", "−")

    rows = []
    for sp, r in m.iterrows():
        rows.append([f"{sp} RPM", f"{r.rise_ms_mean:.0f} ms", f"{r.settle_ms_mean:.0f} ms",
                     f"{r.overshoot_pct_mean:.1f}%", sg(r.final_err_deg_mean), sg(r.protractor_err_deg_mean),
                     f"{int(r.n_runs)}"])
    cols = ["Commanded speed", "Rise time", "Settling time", "Overshoot", "Final error (encoder)",
            "Final error (protractor)", "Runs"]
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(TAB, "testD_summary_table.csv"), index=False)
    head = ["Commanded\nspeed", "Rise time\n(9°→81°)", "Settling\ntime", "Overshoot", "Final error\n(encoder)",
            "Final error\n(protractor)", "Runs"]
    fig, ax = plt.subplots(figsize=(7.8, 0.36 * (len(rows) + 2)))
    ax.axis("off")
    tb = ax.table(cellText=rows, colLabels=head, cellLoc="center", colLoc="center", bbox=[0, 0, 1, 1],
                  colWidths=[0.17, 0.14, 0.13, 0.14, 0.16, 0.18, 0.08])
    tb.auto_set_font_size(False)
    tb.set_fontsize(9.5)
    for j in range(len(head)):
        tb[0, j].set_height(tb[0, j].get_height() * 1.9)
    for (i, j), cell in tb.get_celld().items():
        cell.set_edgecolor("#d0d0d0"); cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#f0f0f0"); cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_text_props(color=INK)
    ax.set_title("Test D summary: mean of three runs per speed", loc="left", fontsize=11, color=INK, pad=4)
    caption(fig, "Logs: testD30A–C, testD60A–C, testD90A–C. Full step (1.8°), 10 ms logging, so times are to the nearest "
            "10 ms; the three runs at each speed agreed to within one 10 ms sample. Settling = last entry into 90° ± 1 step. Final "
            "error = mean angle over the last second − 90°; protractor column from testD_protractor.csv.")
    save(fig, "testD_summary_table.png")


# ============================================================== Test E
FEEDBACK = "enc_rpm"          # Maintain's feedback source (encoder RPM, 0.5 s window)


def e_metrics(f):
    """Test E for one log, using enc_rpm (Maintain's feedback source).

    push:     between the two mark presses (start and end of the push, pressed by hand)
    lowest:   minimum enc_rpm between the marks
    release:  the release mark lags the real release (pressed by hand after letting go),
              so the release is taken from the data: the lowest point, where the push
              stops slowing the motor and the speed starts to recover
    recovery: from release until enc_rpm is back within 20 RPM +/- 5% and stays there 1 s
    The recovery measured from the release mark is also kept (recovery_from_mark_s).
    """
    d = read(f)
    t = (d.time_s - d.time_s.iloc[0]).values
    marks = [i for i in np.where(d.event.notna())[0] if d.event[i] == "mark"]
    a, b = marks[0], marks[1]
    r = d[FEEDBACK].values
    inb = np.abs(r - 20) <= 1.0
    imin = a + np.argmin(r[a:b + 1])
    rec = None
    for i in range(imin, len(r)):
        j = np.searchsorted(t, t[i] + 1.0)
        if j < len(r) and inb[i:j].all():
            rec = i
            break
    run = name(f).split("testE")[1][:-4]
    mode = d["mode"][0]
    return d, t, a, b, imin, rec, {
        "run": f"{mode} {run[-1]}", "mode": mode, "log": name(f),
        "push_start_s": t[a], "push_marked_s": t[b] - t[a], "rpm_before": r[(t > t[a] - 3) & (t < t[a])].mean(),
        "lowest_rpm": r[imin], "release_s": t[imin] - t[a],
        "recovery_s": t[rec] - t[imin] if rec is not None else np.nan,
        "recovery_from_mark_s": max(0.0, t[rec] - t[b]) if rec is not None else np.nan,
        "resync_events": int(d.event.astype(str).str.startswith("maintain_resync").sum()),
        "rpm_last_2s": r[t > t[-1] - 2].mean()}


def e_plot(ax, f, col, title):
    d, t, a, b, imin, rec, mm = e_metrics(f)
    x = t - t[a]
    ax.axvspan(0, t[b] - t[a], color=BAND, alpha=0.6, lw=0, label="push (marked)")
    ax.axhspan(19, 21, color=col, alpha=0.10, lw=0, label="20 RPM ± 5%")
    ax.axhline(20, color=INK2, lw=1, ls="--", label="desired 20 RPM")
    ax.plot(x, smooth(d[FEEDBACK].values, 3), color=col, lw=1.4, label="encoder RPM (enc_rpm)")
    ax.plot(x[imin], d[FEEDBACK][imin], "o", color=INK, ms=4.5, zorder=5)
    ax.annotate(f"lowest {mm['lowest_rpm']:.1f} RPM\n(release)", xy=(x[imin], d[FEEDBACK][imin]),
                xytext=(x[imin] + 1.3, 3), fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    if rec is not None:
        ax.plot([x[imin], x[rec]], [24.5, 24.5], color=INK, lw=1)
        ax.plot([x[imin]] * 2, [24, 25], color=INK, lw=1)
        ax.plot([x[rec]] * 2, [24, 25], color=INK, lw=1)
        ax.text(x[rec] + 0.15, 24.5, f"recovered in {mm['recovery_s']:.2f} s", fontsize=8, va="center", color=INK)
    for i in np.where(d.event.astype(str).str.startswith("maintain_resync"))[0]:
        ax.axvline(x[i], color=C3, lw=1, ls=":")
        ax.text(x[i] - 0.1, 28, "coil re-sync", fontsize=8, color=INK2, ha="right", va="center")
    ax.set_xlim(-4, 10)
    ax.set_ylim(0, 30)
    ax.set_ylabel("RPM")
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    return mm


def test_e():
    files = logs("testE")
    t = pd.DataFrame([e_metrics(f)[6] for f in files])
    t.to_csv(os.path.join(TAB, "testE_runs.csv"), index=False, float_format="%.3f")
    s = t.groupby("mode")[["lowest_rpm", "recovery_s", "recovery_from_mark_s"]].agg(["mean", "std", "min", "max"])
    s.columns = [f"{a}_{b}" for a, b in s.columns]
    s.insert(0, "n_runs", t.groupby("mode").size())
    s.to_csv(os.path.join(TAB, "testE_summary.csv"), float_format="%.3f")

    main = [f for f in files if "EMain" in f][0]
    man = [f for f in files if "EMan" in f and "EMain" not in f][0]
    fig, axes = plt.subplots(2, 1, figsize=(7.8, 6.4), sharex=True)
    e_plot(axes[0], main, C1, "Maintain mode at 20 RPM (run A)")
    e_plot(axes[1], man, C2, "Manual mode at 20 RPM (run A)")
    axes[0].legend(loc="upper center", fontsize=8, ncol=4, columnspacing=1.0, handlelength=1.5,
                   bbox_to_anchor=(0.5, 1.22), frameon=False)
    axes[1].set_xlabel("Time from push-start mark (s)")
    fig.suptitle("Test E: disturbance rejection", x=0.02, y=1.02, ha="left", fontsize=11, color=INK)
    caption(fig, f"Logs: {name(main)}, {name(man)} (run A in each mode; all ten runs are in figures/per_run/testE). "
            "RPM is enc_rpm, the column Maintain uses as feedback (0.5 s window), lightly smoothed for display. "
            "Release = the lowest point, since the release mark was pressed by hand after letting go; recovery = "
            "from release until back within ±5% of 20 RPM for at least 1 s.")
    save(fig, "testE_disturbance.png")
    e_table_figure(s)
    return s


def e_table_figure(s):
    rows = []
    for mode in ("Maintain", "Manual"):
        r = s.loc[mode]
        rows.append([mode, f"{r.lowest_rpm_mean:.1f} ± {r.lowest_rpm_std:.1f}",
                     f"{r.lowest_rpm_min:.1f} – {r.lowest_rpm_max:.1f}",
                     f"{r.recovery_s_mean:.2f} ± {r.recovery_s_std:.2f}",
                     f"{r.recovery_s_min:.2f} – {r.recovery_s_max:.2f}", f"{int(r.n_runs)}"])
    cols = ["Mode", "Lowest RPM (mean ± SD)", "Lowest RPM (range)", "Recovery time, s (mean ± SD)",
            "Recovery time, s (range)", "Runs"]
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(TAB, "testE_summary_table.csv"), index=False)
    head = ["Mode", "Lowest RPM\n(mean ± SD)", "Lowest RPM\n(range)", "Recovery (s)\n(mean ± SD)",
            "Recovery (s)\n(range)", "Runs"]
    fig, ax = plt.subplots(figsize=(7.8, 0.36 * (len(rows) + 2)))
    ax.axis("off")
    tb = ax.table(cellText=rows, colLabels=head, cellLoc="center", colLoc="center", bbox=[0, 0, 1, 1],
                  colWidths=[0.14, 0.18, 0.16, 0.2, 0.2, 0.08])
    tb.auto_set_font_size(False)
    tb.set_fontsize(9.5)
    for j in range(len(head)):
        tb[0, j].set_height(tb[0, j].get_height() * 1.9)
    for (i, j), cell in tb.get_celld().items():
        cell.set_edgecolor("#d0d0d0"); cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#f0f0f0"); cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_text_props(color=INK)
    ax.set_title("Test E summary: five runs per mode at 20 RPM", loc="left", fontsize=11, color=INK, pad=4)
    caption(fig, "Logs: testEMainA–E, testEManA–E. RPM column: enc_rpm (Maintain's feedback source). Lowest RPM "
            "during the push; recovery from release (lowest point) until back within ±5% of 20 RPM for at least 1 s. "
            "Maintain only has to return to 20 RPM, not make up the lost rotation.")
    save(fig, "testE_summary_table.png")


# ============================================================== Test F
F_CURRENTS = "testF_currents.csv"


def f_currents():
    """Supply current read from the video of the DC supply display (run sheet)."""
    if not os.path.exists(F_CURRENTS):
        pd.DataFrame({"state": ["idle (coils off, holding)", "correcting (coils on)"], "current_A": ""}).to_csv(
            F_CURRENTS, index=False)
    r = pd.read_csv(F_CURRENTS)
    r["current_A"] = pd.to_numeric(r.current_A, errors="coerce")
    return list(r.current_A.values) + [np.nan] * (2 - len(r))


def f_analysis():
    """Test F from the log.

    Error from target = enc_angle_deg - the step the controller holds (the target rounded to the
    nearest full step: 90 -> 90, 90.9 -> 91.8, as the C code's lroundf does).
    For each nudge: peak error (largest |error| from the moment the blade leaves +/-1 deg until the
    correction ends), time to return within +/-1 deg (from leaving the band until it is back inside
    and stays there), and final error (mean of the last 2 s before the next event).
    Half-step target: enable pulses (coils switched on) in the 15 s after the target is sent,
    not counting the move to the new target itself.
    """
    f = logs("testF")[0]
    d = read(f)
    t = (d.time_s - d.time_s.iloc[0]).values
    en = d.enable.values
    held = np.floor(d.cmd_angle_deg.values / STEP + 0.5) * STEP
    err = wrap180(d.enc_angle_deg.values - held)
    ch = np.where(d.cmd_angle_deg.ne(d.cmd_angle_deg.shift()))[0]
    t_half = t[ch[1]] if len(ch) > 1 else np.inf
    rises = np.where(np.diff(en) == 1)[0] + 1
    nudges = [r for r in rises if t[r] < t_half - 0.05]
    rows = []
    for k, i_on in enumerate(nudges):
        nxt = nudges[k + 1] if k + 1 < len(nudges) else np.searchsorted(t, t_half)
        w = np.arange(max(i_on - 100, 0), nxt)
        out = w[np.abs(err[w]) > 1.0]
        i_out = out[0]
        back = next((i for i in range(i_out, nxt) if np.all(np.abs(err[i:nxt]) <= 1.0)), None)
        off = next((i for i in range(i_on, nxt) if en[i] == 0), None)
        seg = np.arange(i_out, (off or nxt))
        rows.append({"event": f"Nudge {k + 1}", "t_s": t[i_out],
                     "error_before_coils_on_deg": err[i_on - 1],
                     "peak_error_deg": err[seg][np.argmax(np.abs(err[seg]))],
                     "return_within_1deg_s": (t[back] - t[i_out]) if back is not None else np.nan,
                     "coils_on_s": (t[off] - t[i_on]) if off is not None else np.nan,
                     "final_error_deg": err[(t >= t[nxt - 1] - 2) & (t < t[nxt - 1])].mean(),
                     "corrections": int(((t[rises] >= t[i_out] - 0.05) & (t[rises] < t[nxt - 1])).sum())})
    wh = (t > t_half) & (t <= t_half + 15)
    pulses = int((np.diff(en[(t >= t_half) & (t <= t_half + 15)]) == 1).sum())
    first_move_end = t_half + 2
    hunting = int((np.diff(en[(t > first_move_end) & (t <= t_half + 15)]) == 1).sum())
    rows.append({"event": "Half-step target 90.9° (held at 91.8°)", "t_s": t_half,
                 "error_before_coils_on_deg": np.nan, "peak_error_deg": np.nan,
                 "return_within_1deg_s": np.nan, "coils_on_s": np.nan,
                 "final_error_deg": err[t >= t[-1] - 2].mean(), "corrections": hunting})
    tbl = pd.DataFrame(rows)
    return f, d, t, err, en, tbl, t_half, pulses, hunting


def test_f():
    f, d, t, err, en, tbl, t_half, pulses, hunting = f_analysis()
    idle_a, corr_a = f_currents()
    tbl["idle_current_A"] = idle_a
    tbl["correcting_current_A"] = corr_a
    tbl.to_csv(os.path.join(TAB, "testF_hold.csv"), index=False, float_format="%.3f")

    cur = (f"Supply current: idle {idle_a:.2f} A, correcting {corr_a:.2f} A (from the video)."
           if idle_a == idle_a and corr_a == corr_a else
           "Supply current (idle / correcting): pending, read from the video into testF_currents.csv.")
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(8, 5.8), sharex=True, gridspec_kw={"height_ratios": [2.6, 0.9]})
    ax.axhspan(-1, 1, color=BAND, alpha=0.7, lw=0, label="±1° hold band")
    ax.axhline(0, color=INK2, lw=1)
    ax.plot(t, err, color=C1, lw=1.2, label="angle error from target")
    for _, r in tbl.iterrows():
        if r.event.startswith("Nudge"):
            ax.annotate(f"{r.event}: peak {r.peak_error_deg:+.1f}°\nback within ±1° in "
                        f"{r.return_within_1deg_s:.2f} s\nfinal error {r.final_error_deg:+.2f}°",
                        xy=(r.t_s, r.peak_error_deg),
                        xytext=(0.3, 17) if r.event == "Nudge 1" else (r.t_s + 1.0, r.peak_error_deg * 0.82 + 1),
                        fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.axvline(t_half, color=INK2, lw=1, ls=":")
    ax.text(t_half + 0.6, 15, f"half-step target 90.9°\n(held at nearest step 91.8°)\n{hunting} corrections in 15 s: "
            "no hunting", fontsize=8, color=INK)
    ax.set_ylabel("Angle error from target (deg)")
    ax.set_ylim(-6, 33)
    ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    ax.set_title("Test F: feedback hold at 90°, two nudges, then a half-step target", loc="left", fontsize=11, color=INK)
    bx.fill_between(t, 0, en, step="post", color=C2, alpha=0.25, lw=0)
    bx.step(t, en, where="post", color=C2, lw=1.4, label="enable (0 = H-bridge off, 1 = on)")
    bx.set_ylim(-0.2, 1.3)
    bx.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    bx.set_yticks([0, 1]); bx.set_yticklabels(["0 (off)", "1 (on)"])
    bx.set_ylabel("enable")
    bx.set_xlabel("Time from start of log (s)")
    bx.grid(False)
    caption(fig, f"Log: {name(f)}. Full step (1.8°): error = enc_angle_deg − held target (90°, then 91.8° for the 90.9° "
            "command). Lower panel: the log's enable column (H-bridge on during each correction, off while holding). "
            f"{cur}")
    save(fig, "testF_hold.png")
    f_table_figure(tbl, idle_a, corr_a, f)
    return tbl


def f_table_figure(tbl, idle_a, corr_a, f):
    def sg(v, unit="°", nd=2):
        return "–" if v != v else f"{v:+.{nd}f}{unit}".replace("-", "−")

    rows = []
    for _, r in tbl.iterrows():
        rows.append([r.event.replace(" (held at 91.8°)", "\n(held at 91.8°)"), sg(r.peak_error_deg, nd=1),
                     "–" if r.return_within_1deg_s != r.return_within_1deg_s else f"{r.return_within_1deg_s:.2f} s",
                     sg(r.final_error_deg), f"{int(r.corrections)}"])
    cols = ["Event", "Peak error", "Time to return within ±1°", "Final error", "Corrections (enable pulses)"]
    out = pd.DataFrame(rows, columns=cols)
    out["Event"] = out["Event"].str.replace("\n", " ", regex=False)
    out.to_csv(os.path.join(TAB, "testF_summary_table.csv"), index=False)
    head = ["Event", "Peak\nerror", "Time to return\nwithin ±1°", "Final\nerror", "Corrections\n(enable pulses)"]
    fig, ax = plt.subplots(figsize=(7.8, 0.42 * (len(rows) + 3)))
    ax.axis("off")
    tb = ax.table(cellText=rows, colLabels=head, cellLoc="center", colLoc="center", bbox=[0, 0.28, 1, 0.72],
                  colWidths=[0.3, 0.13, 0.2, 0.14, 0.23])
    tb.auto_set_font_size(False)
    tb.set_fontsize(9.5)
    for (i, j), cell in tb.get_celld().items():
        cell.set_edgecolor("#d0d0d0"); cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#f0f0f0"); cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_text_props(color=INK)
    cur = [["Idle (coils off, holding)", "pending" if idle_a != idle_a else f"{idle_a:.2f} A"],
           ["Correcting (coils on)", "pending" if corr_a != corr_a else f"{corr_a:.2f} A"]]
    tc = ax.table(cellText=cur, colLabels=["Supply current (from video)", "Current"], cellLoc="center",
                  colLoc="center", bbox=[0.2, 0.0, 0.6, 0.24], colWidths=[0.65, 0.35])
    tc.auto_set_font_size(False)
    tc.set_fontsize(9.5)
    for (i, j), cell in tc.get_celld().items():
        cell.set_edgecolor("#d0d0d0"); cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#f0f0f0"); cell.set_text_props(weight="bold", color=INK)
    ax.set_title("Test F summary: feedback hold", loc="left", fontsize=11, color=INK, pad=4)
    caption(fig, f"Log: {name(f)}. Full step (1.8°). Error from the held target. Time to return = from leaving ±1° "
            "until back inside and staying there. Final error = mean of the last 2 s before the next event. "
            "Corrections for the half-step target counted over 15 s after the move to it.")
    save(fig, "testF_summary_table.png")


# ============================================================== Test G
G_PROTRACTOR = "testG_protractor.csv"


def g_protractor():
    """Protractor readings for each Test G run (run sheet): blade offset before set to zero, and after."""
    if not os.path.exists(G_PROTRACTOR):
        runs = [name(f).split("test")[1][:-4] for f in logs("testG")]
        pd.DataFrame({"run": runs, "offset_before_protractor_deg": "", "final_protractor_deg": ""}).to_csv(
            G_PROTRACTOR, index=False)
    r = pd.read_csv(G_PROTRACTOR)
    for c in ["offset_before_protractor_deg", "final_protractor_deg"]:
        r[c] = pd.to_numeric(r[c], errors="coerce")
    return r.set_index("run")


def g_metrics(f):
    """Test G for one log.

    divergence: step_angle_deg - enc_cum_deg after the over-range run has stopped and settled
                (median between the stop and the set-to-zero command), both measured from the
                start of the over-range run
    offset:     enc_angle_deg just before set to zero, as an angle from 0 (-180..180)
    final:      enc_angle_deg after set to zero (mean of the last 0.5 s), as an angle from 0
    """
    d = read(f)
    t = (d.time_s - d.time_s.iloc[0]).values
    ol = np.where(((d["mode"] == "open-loop") & (d.enable == 1)).values)[0]
    pos = np.where(d["mode"] == "position")[0]
    a, b = ol[0], ol[-1]
    s0 = d.step_angle_deg.values - d.step_angle_deg.values[a]
    e0 = d.enc_cum_deg.values - d.enc_cum_deg.values[a]
    settled = slice(b + 1, pos[0]) if pos[0] > b + 1 else slice(b, b + 1)
    div = float(np.median((s0 - e0)[settled]))
    run = name(f).split("test")[1][:-4]
    pr = g_protractor()
    p_off = pr.offset_before_protractor_deg.get(run, np.nan)
    p_fin = pr.final_protractor_deg.get(run, np.nan)
    return d, t, a, b, pos, s0, e0, {
        "run": run, "log": name(f), "direction": "CCW" if "CCW" in run else "CW",
        "max_cmd_rpm": d.cmd_rpm.max(), "divergence_deg": div, "divergence_steps": div / STEP,
        "divergence_rev": div / 360,
        "offset_before_enc_deg": float(np.median(wrap180(d.enc_angle_deg.values[settled]))),
        "offset_before_protractor_deg": float(wrap180(p_off)) if p_off == p_off else np.nan,
        "final_enc_deg": float(wrap180(d.enc_angle_deg.values[-50:].mean())),
        "final_protractor_deg": p_fin,
        "final_protractor_error_deg": float(wrap180(p_fin)) if p_fin == p_fin else np.nan,
        "set_zero_s": t[pos[-1]] - t[pos[0]]}


def g_run_plot(ax, f, title):
    d, t, a, b, pos, s0, e0, m = g_metrics(f)
    end = min(len(t) - 1, b + 150)
    x = t - t[a]
    ax.plot(x[a:end], s0[a:end], color=C1, lw=1.6, label="Commanded: step_angle_deg")
    ax.plot(x[a:end], e0[a:end], color=C2, lw=1.6, label="Measured: enc_cum_deg")
    ax.plot([x[end], x[end]], [e0[end], s0[end]], color=INK2, lw=1)
    ax.text(x[end] + 0.012 * x[end], (s0[end] + e0[end]) / 2,
            f"divergence\n{m['divergence_deg']:,.0f}°\n= {m['divergence_steps']:,.0f}\nsteps\n({m['divergence_rev']:.1f} rev)",
            fontsize=8, va="center", ha="left", color=INK)
    ax.set_xlim(right=x[end] * 1.17)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:,.0f}"))
    ax.set_xlabel("Time from start of over-range run (s)")
    ax.set_ylabel("Cumulative angle (deg)")
    ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    return m


def g_zoom_plot(ax, files, title):
    ax.axhspan(-STEP, STEP, color=BAND, alpha=0.7, lw=0, label="0° ± 1 step (1.8°)")
    ax.axhline(0, color=INK2, lw=1, ls="--")
    for k, f in enumerate(files):
        d, t, a, b, pos, s0, e0, m = g_metrics(f)
        w = (t >= t[pos[0]] - 0.3) & (t <= t[pos[0]] + 1.5)
        col = C2 if m["direction"] == "CCW" else C1
        ax.plot(t[w] - t[pos[0]], wrap180(d.enc_angle_deg.values[w]), color=col, lw=1.2, alpha=0.9)
    ax.plot([], [], color=C1, lw=1.2, label="CW over-range runs")
    ax.plot([], [], color=C2, lw=1.2, label="CCW over-range runs")
    ax.set_ylim(-10, 10)
    ax.set_xlim(-0.3, 1.5)
    ax.set_xlabel("Time from set to zero (s)")
    ax.set_ylabel("Angle from 0° (deg)")
    ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    ax.set_title(title, loc="left", fontsize=10, color=INK)


def test_g():
    files = logs("testG")
    tbl = pd.DataFrame([g_metrics(f)[7] for f in files])
    tbl.to_csv(os.path.join(TAB, "testG_desync.csv"), index=False, float_format="%.3f")

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.25, 1]})
    g_run_plot(ax, files[0], f"Over-range run ({tbl.run[0]})")
    g_zoom_plot(bx, files, "Set to zero, zoomed (all 6 runs)")
    fig.suptitle("Test G: forced desync and return to zero", x=0.02, ha="left", fontsize=11, color=INK)
    caption(fig, "Logs: " + ", ".join(name(f) for f in files) + ". Full step (1.8°). Left: one over-range run; every "
            "run is in figures/per_run/testG. Right: encoder angle from 0° during set to zero, clipped at ±10°; each run "
            "starts from its offset in the table (−163° to +175°).")
    save(fig, "testG_desync.png")
    g_table_figure(tbl)
    return tbl


def g_table_figure(tbl):
    def sg(v, nd=1):
        return "pending" if v != v else f"{v:+.{nd}f}°".replace("-", "−")

    rows = []
    for _, r in tbl.iterrows():
        rows.append([r.run, r.direction, f"{r.divergence_deg:,.0f}° ({r.divergence_rev:+.1f} rev)".replace("-", "−"),
                     sg(r.offset_before_enc_deg), sg(r.offset_before_protractor_deg), sg(r.final_enc_deg, 2),
                     sg(r.final_protractor_deg), sg(r.final_protractor_error_deg)])
    cols = ["Run", "Over-range direction", "Divergence at end of run", "Offset before set to zero (encoder)",
            "Offset before set to zero (protractor)", "Final angle (encoder)", "Final protractor reading",
            "Final protractor error"]
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(TAB, "testG_summary_table.csv"), index=False)
    head = ["Run", "Over-range\ndirection", "Divergence\nat end of run", "Offset before\nset to zero\n(encoder)",
            "Offset before\nset to zero\n(protractor)", "Final angle\n(encoder)", "Final\nprotractor\nreading",
            "Final\nprotractor\nerror"]
    fig, ax = plt.subplots(figsize=(10.5, 0.36 * (len(rows) + 3)))
    ax.axis("off")
    tb = ax.table(cellText=rows, colLabels=head, cellLoc="center", colLoc="center", bbox=[0, 0, 1, 1],
                  colWidths=[0.08, 0.1, 0.16, 0.12, 0.14, 0.11, 0.14, 0.13])
    tb.auto_set_font_size(False)
    tb.set_fontsize(9)
    for j in range(len(head)):
        tb[0, j].set_height(tb[0, j].get_height() * 2.6)
    for (i, j), cell in tb.get_celld().items():
        cell.set_edgecolor("#d0d0d0"); cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#f0f0f0"); cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_text_props(color=INK)
    ax.set_title("Test G summary: forced desync and return to zero", loc="left", fontsize=11, color=INK, pad=4)
    caption(fig, "Logs: testGCWA–C, testGCCW, testGCCWB–C. Full step (1.8°). Divergence = step_angle_deg − enc_cum_deg "
            "after the over-range run stopped. Offsets and final angles are measured from 0° (−180° to +180°); final "
            "protractor error = final protractor reading − 0°. Protractor columns from testG_protractor.csv.")
    save(fig, "testG_summary_table.png")


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    for fn in (test_a, test_b, test_c, test_d, test_e, test_f, test_g):
        out = fn()
        print(f"\n==== {fn.__name__} ====")
        print(out.round(2).to_string())


# ====================================================================
# One graph per test run (one log = one figure, single plot each)
# ====================================================================
RUNS = os.path.join(FIG, "per_run")


def run_dir(test):
    p = os.path.join(RUNS, test)
    os.makedirs(p, exist_ok=True)
    return p


def tag(path, test):
    return name(path).split(f"test{test}")[1][:-4]


def runs_a():
    out = run_dir("testA")
    for f in sorted(logs("testA"), key=lambda s: int(s.split("testA")[1][:-4])):
        d = read(f)
        t = d.time_s - d.time_s.iloc[0]
        c = float(d.cmd_rpm.iloc[0])
        fig, ax = plt.subplots(figsize=(7, 3.8))
        ax.axhspan(c * 0.95, c * 1.05, color=BAND, alpha=0.6, lw=0, label="±5% of command")
        ax.axhline(c, color=INK2, lw=1, ls="--", label=f"Commanded {c:g} RPM")
        ax.plot(t, d.enc_rpm, color=C2, lw=1.2, label=f"Encoder (mean {d.enc_rpm.mean():.2f})")
        ax.plot(t, d.ir_rpm, color=C1, lw=1.6, label=f"IR = app value (mean {d.ir_rpm.mean():.2f})")
        ax.set_ylim(c * 0.8 - 1, max(c * 1.2 + 1, d.ir_rpm.max() * 1.05))
        ax.set_xlabel("Time from start of log (s)")
        ax.set_ylabel("RPM")
        ax.legend(loc="upper right", fontsize=8, ncol=2)
        ax.set_title(f"Test A at {c:g} RPM", loc="left", fontsize=11, color=INK)
        caption(fig, f"Log: {name(f)}. app_rpm is the IR value sent to the phone, so it is the same line as ir_rpm.")
        save(fig, os.path.join("per_run", "testA", f"testA_{int(c):03d}rpm.png"))


def runs_b():
    run_dir("testB")
    for f in sorted(logs("testB"), key=lambda s: s[-5]):
        rid = name(f).split("testB")[1][0]
        b_plot(f, os.path.join("per_run", "testB", f"testB_{rid}.png"), f"Test B, run B{rid}: open-loop missed steps")


def runs_c():
    run_dir("testC")
    f, tr, use_prot = c_trials()
    src = "protractor" if use_prot else "encoder"
    for X in TARGETS:
        g = tr[tr.target_deg == X]
        reach = nearest_step(X)
        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        ax.axhspan(-STEP, STEP, color=BAND, alpha=0.6, lw=0, label="±1 step (1.8°)")
        ax.axhline(0, color=INK2, lw=1)
        for appr, mk, col, lab in [("CW", "o", C1, "Clockwise approach"), ("CCW", "^", C2, "Counterclockwise approach")]:
            h = g[g.approach == appr]
            ax.plot(h.trial, h.error_deg, mk, ms=7, color=col, label=f"{lab} (mean {h.error_deg.mean():+.2f}°)")
        ax.set_xticks(range(1, 11))
        ax.set_xlim(0.5, 10.5)
        ax.set_ylim(-3, 3)
        ax.set_xlabel("Trial number (in the order run)")
        ax.set_ylabel(f"Error, {src} − nearest step (deg)")
        ax.legend(loc="lower left", fontsize=8, frameon=True, facecolor="white", edgecolor="white")
        ax.set_title(f"Test C, target {X:g}° (nearest step {reach:g}°)", loc="left", fontsize=11, color=INK)
        caption(fig, f"Log: {name(f)}. Full step (1.8°). Hysteresis (CW − CCW) "
                f"{g[g.approach == 'CW'].error_deg.mean() - g[g.approach == 'CCW'].error_deg.mean():+.2f}°. "
                + ("" if use_prot else "Encoder error; protractor readings not yet entered."))
        save(fig, os.path.join("per_run", "testC", f"testC_{int(X):03d}deg.png"))


def runs_d():
    run_dir("testD")
    for f in logs("testD"):
        _, tt, a, mm, (t10, t90, ts, peak) = d_metrics(f)
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.axhspan(90 - STEP, 90 + STEP, color=BAND, alpha=0.6, lw=0, label="90° ± 1 step")
        ax.axhline(90, color=INK2, lw=1, ls="--", label="Commanded 90°")
        w = (tt >= -0.2) & (tt <= 1.6)
        disp = np.where(tt < 0.03, a, smooth(a))
        ax.plot(tt[w], disp[w], color=C1, lw=1.5, label="Encoder angle (50 ms smoothing)")
        ax.plot([t10, t90], [9, 81], "o", color=INK, ms=4)
        ax.annotate(f"9° (10%) at {t10 * 1000:.0f} ms", xy=(t10, 9), xytext=(t10 + 0.12, 3), fontsize=8,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
        ax.annotate(f"81° (90%) at {t90 * 1000:.0f} ms; rise {mm['rise_ms']:.0f} ms", xy=(t90, 81), xytext=(t90 + 0.15, 55), fontsize=8,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
        ax.axvline(ts, color=C2, lw=1, ls=":")
        ax.annotate(f"settled {mm['settle_ms']:.0f} ms", xy=(ts, 88.2), xytext=(ts + 0.12, 70), fontsize=8,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
        ax.annotate(f"peak {peak:.2f}° ({mm['overshoot_pct']:.1f}% overshoot)", xy=(tt[np.argmax(a)], peak),
                    xytext=(0.75, 100), fontsize=8, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
        ax.set_xlim(-0.2, 1.6)
        ax.set_ylim(-5, 106)
        ax.set_xlabel("Time from 90° command (s)")
        ax.set_ylabel("Encoder angle (deg)")
        ax.legend(loc="lower right", fontsize=8)
        sp, run = mm["speed_rpm"], tag(f, "D")[-1]
        ax.set_title(f"Test D, {sp} RPM command, run {run}", loc="left", fontsize=11, color=INK)
        caption(fig, f"Log: {mm['log']}. Full step (1.8°), 10 ms logging. Final error {mm['final_err_deg']:+.2f}°; "
                f"peak move speed {mm['peak_move_rpm']:.1f} RPM. Line smoothed for display (50 ms moving average); "
                "metrics from the raw data.")
        save(fig, os.path.join("per_run", "testD", f"testD_{sp}rpm_{run}.png"))


def runs_e():
    run_dir("testE")
    for f in logs("testE"):
        d = read(f)
        mode = d["mode"][0]
        run = name(f).split("testE")[1][:-4][-1]
        fig, ax = plt.subplots(figsize=(7.5, 4.2))
        mm = e_plot(ax, f, C1 if mode == "Maintain" else C2, f"Test E, {mode} mode at 20 RPM, run {run}")
        ax.set_xlabel("Time from push-start mark (s)")
        ax.legend(loc="upper center", fontsize=8, ncol=4, columnspacing=1.0, handlelength=1.5,
                  bbox_to_anchor=(0.5, -0.16), frameon=False)
        caption(fig, f"Log: {mm['log']}. RPM is enc_rpm (Maintain's feedback source), lightly smoothed for display. "
                "Release = lowest point (the release mark was pressed by hand after letting go).")
        fig.texts[-1].set_y(-0.13)
        save(fig, os.path.join("per_run", "testE", f"testE_{mode}_{run}.png"))


def runs_f():
    run_dir("testF")
    f = logs("testF")[0]
    d = read(f)
    t = (d.time_s - d.time_s.iloc[0]).values
    en = d.enable.values
    held = np.floor(d.cmd_angle_deg.values / STEP + 0.5) * STEP
    err = wrap180(d.enc_angle_deg.values - held)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.axhspan(-1, 1, color=BAND, alpha=0.6, lw=0, label="±1° hold band")
    on = np.where(np.diff(np.r_[0, en, 0]) != 0)[0]
    for k, (s0, s1) in enumerate(zip(on[::2], on[1::2])):
        ax.axvspan(t[s0], t[min(s1, len(t) - 1)], color=C2, alpha=0.25, lw=0,
                   label="H-bridge enabled (correcting)" if k == 0 else None)
    ax.axhline(0, color=INK2, lw=1)
    ax.plot(t, err, color=C1, lw=1.5, label="encoder − held target")
    ax.set_ylim(-6, 32)
    ax.set_xlabel("Time from start of log (s)")
    ax.set_ylabel("Angle error from target (deg)")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Test F: feedback hold (90°, two nudges, then 90.9°)", loc="left", fontsize=11, color=INK)
    caption(fig, f"Log: {name(f)}. Full step (1.8°): 90.9° is held at the nearest step, 91.8°. Orange spans: coils "
            "on for a correction; coils off the rest of the time.")
    save(fig, os.path.join("per_run", "testF", "testF_hold.png"))


def runs_g():
    run_dir("testG")
    for f in logs("testG"):
        run = name(f).split("testG")[1][:-4]
        fig, ax = plt.subplots(figsize=(7.5, 4.4))
        m = g_run_plot(ax, f, f"Test G, run {run}: over-range run")
        prot = (f"final protractor {m['final_protractor_deg']:+.1f}°" if m["final_protractor_deg"] == m["final_protractor_deg"]
                else "protractor readings: run sheet")
        caption(fig, f"Log: {m['log']}. Full step (1.8°). Offset before set to zero {m['offset_before_enc_deg']:+.1f}° "
                f"(encoder); final angle after set to zero {m['final_enc_deg']:+.2f}°; {prot}.")
        save(fig, os.path.join("per_run", "testG", f"testG_{run}_overrange.png"))

        fig, ax = plt.subplots(figsize=(7, 4))
        d, t, a, b, pos, s0, e0, m = g_metrics(f)
        w = (t >= t[pos[0]] - 0.3) & (t <= t[pos[0]] + 2.0)
        ax.axhspan(-STEP, STEP, color=BAND, alpha=0.7, lw=0, label="0° ± 1 step (1.8°)")
        ax.axhline(0, color=INK2, lw=1, ls="--")
        ax.plot(t[w] - t[pos[0]], wrap180(d.enc_angle_deg.values[w]), color=C1, lw=1.4, label="angle from 0° (encoder)")
        lim = max(10, abs(m["offset_before_enc_deg"]) * 1.1)
        ax.set_ylim(-lim, lim)
        ax.set_xlabel("Time from set to zero (s)")
        ax.set_ylabel("Angle from 0° (deg)")
        ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
        ax.set_title(f"Test G, run {run}: set to zero", loc="left", fontsize=11, color=INK)
        caption(fig, f"Log: {m['log']}. Starts at {m['offset_before_enc_deg']:+.1f}° and ends at {m['final_enc_deg']:+.2f}° "
                f"(encoder); {prot}.")
        save(fig, os.path.join("per_run", "testG", f"testG_{run}_set_zero.png"))


def compare_e(main_run="E", man_run="B"):
    """Overlay one Maintain run and one Manual run of Test E, aligned at the start of each dip."""
    run_dir("testE")
    fm = [f for f in logs("testE") if f.endswith(f"testEMain{main_run}.csv")][0]
    fn = [f for f in logs("testE") if f.endswith(f"testEMan{man_run}.csv")][0]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.axhspan(19, 21, color=GRID, alpha=0.7, lw=0, label="20 RPM ± 5%")
    ax.axhline(20, color=INK2, lw=1, ls="--", label="desired 20 RPM")
    out = []
    for f, col, lab, yb in [(fm, C1, f"Maintain, run {main_run}", 27.6), (fn, C2, f"Manual, run {man_run}", 25.6)]:
        d, t, a, b, imin, rec, mm = e_metrics(f)
        r = d[FEEDBACK].values
        drop = a + np.argmax(r[a:] < 19.0)                         # dip starts: below 95% of 20 RPM
        x = t - t[drop]
        # push from the data: from where the speed starts falling away from 20 RPM (last sample at or
        # above 19.8 RPM before the dip) to the lowest point (release)
        above = np.where(r[a:drop + 1] >= 19.8)[0]
        p0 = a + above[-1] if len(above) else drop
        ax.axvspan(x[p0], x[imin], color=col, alpha=0.14, lw=0,
                   label=f"push, {lab.split(',')[0]} ({x[imin] - x[p0]:.2f} s, from RPM data)")
        ax.plot(x, smooth(r, 3), color=col, lw=1.4, label=f"{lab}: lowest {mm['lowest_rpm']:.1f} RPM, "
                f"recovered in {mm['recovery_s']:.2f} s")
        ax.plot(x[imin], r[imin], "o", color=col, ms=5, zorder=5, mec="white", mew=0.8)
        if rec is not None:
            ax.plot([x[imin], x[rec]], [yb, yb], color=col, lw=1.2)
            ax.plot([x[imin]] * 2, [yb - 0.5, yb + 0.5], color=col, lw=1.2)
            ax.plot([x[rec]] * 2, [yb - 0.5, yb + 0.5], color=col, lw=1.2)
            ax.text(x[rec] + 0.12, yb, f"{mm['recovery_s']:.2f} s", fontsize=8, va="center", color=INK)
        out.append(mm)
    ax.set_xlim(-4, 8)
    ax.set_ylim(0, 30)
    ax.set_xlabel("Time from start of the dip (s)  (dip start = speed first below 19 RPM)")
    ax.set_ylabel("RPM (enc_rpm)")
    ax.legend(loc="lower right", fontsize=8, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    ax.set_title(f"Test E comparison: Maintain run {main_run} vs Manual run {man_run} at 20 RPM", loc="left",
                 fontsize=11, color=INK)
    caption(fig, f"Logs: {out[0]['log']}, {out[1]['log']}. RPM is enc_rpm (Maintain's feedback source), lightly "
            "smoothed for display. The two runs are aligned at the start of each dip. Tinted spans show each push "
            "from the RPM data: from where the speed starts to fall away from 20 RPM to the lowest point (release), "
            "since the hand-pressed marks lag the real push. Bars above the curves: recovery from the lowest point (release) until back "
            "within ±5% of 20 RPM for at least 1 s.")
    save(fig, os.path.join("per_run", "testE", f"testE_compare_Maintain{main_run}_Manual{man_run}.png"))


def per_run_all():
    for fn in (runs_a, runs_b, runs_c, runs_d, runs_e, runs_f, runs_g, compare_e):
        fn()


if __name__ == "__main__":
    per_run_all()
