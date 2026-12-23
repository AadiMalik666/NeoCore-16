"""
Dark-themed Matplotlib + NumPy visualizations:
1. build_preset_comparison_figure: Exact 5-figure layout matching the report screenshots
   (Total Cycles, Original vs Optimized, 3x Instruction Mix Pies, M=1..5 Line Graph, CPI Bar Chart)
   for the hardcoded preset .asm programs.
2. build_custom_runs_figure: Separate 2x2 analytics dashboard strictly for user-written/custom codes.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from assembler import AssembledProgram
from processor import ProcessorSpec
from simulator import SimulationResult, simulate

DARK_FIG = "#1E1E2E"
DARK_AX = "#262637"
DARK_GRID = "#3B3D52"
TXT_MAIN = "#CDD6F4"
TXT_MUTED = "#A6ADC8"

PALETTE = ["#89B4FA", "#F9E2AF", "#F38BA8", "#A6E3A1", "#94E2D5", "#CBA6F7", "#FAB387", "#74C7EC"]


def _style_dark_axes(ax: plt.Axes) -> None:
    ax.set_facecolor(DARK_AX)
    ax.tick_params(colors=TXT_MAIN, labelsize=8.5)
    ax.xaxis.label.set_color(TXT_MUTED)
    ax.yaxis.label.set_color(TXT_MUTED)
    ax.title.set_color(TXT_MAIN)
    ax.grid(True, color=DARK_GRID, linestyle="--", linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(DARK_GRID)


def build_preset_comparison_figure(
    presets: dict[str, tuple[AssembledProgram, SimulationResult]],
    spec: ProcessorSpec,
) -> plt.Figure:
    """
    Build the 5-figure Preset Programs Comparison matching the reference report:
      Row 0: Figure 1 (Total cycles P1-P3) | Figure 2 (Original vs Optimized for P2 & P3)
      Row 1: Figure 3 (Instruction mix: 3 side-by-side pie charts for P1, P2, P3)
      Row 2: Figure 4 (Total cycles as M=1..5) | Figure 5 (CPI across P1, P2, P2 opt, P3, P3 opt)
    """
    plt.rcParams.update({"text.color": TXT_MAIN, "axes.edgecolor": DARK_GRID})
    fig = plt.figure(figsize=(13.5, 11.5), facecolor=DARK_FIG)
    outer = gridspec.GridSpec(3, 1, figure=fig, height_ratios=[1.0, 1.05, 1.0], hspace=0.42, top=0.93, bottom=0.05, left=0.06, right=0.96)

    fig.suptitle(
        f"Preset Programs Comparison (P1, P2, P3 & Optimized)  —  K=0x{spec.config.k:X}, N={spec.config.loop_n}, M={spec.config.mem_cost_m}",
        fontsize=12.5,
        fontweight="bold",
        color="#89B4FA",
        y=0.975,
    )

    # --- Row 0: Figure 1 (left) & Figure 2 (right) ---
    row0 = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[0], wspace=0.22)
    ax1 = fig.add_subplot(row0[0, 0])
    ax2 = fig.add_subplot(row0[0, 1])
    _style_dark_axes(ax1)
    _style_dark_axes(ax2)

    p1_res = presets["Program 1"][1]
    p2_res = presets["Program 2"][1]
    p3_res = presets["Program 3"][1]
    p2_opt_res = presets["Program 2 (Opt)"][1]
    p3_opt_res = presets["Program 3 (Opt)"][1]

    # Figure 1: Total cycles per program
    f1_labels = ["Program 1", "Program 2", "Program 3"]
    f1_vals = [p1_res.cycles, p2_res.cycles, p3_res.cycles]
    f1_colors = ["#89B4FA", "#FAB387", "#A6E3A1"]
    bars1 = ax1.bar(f1_labels, f1_vals, width=0.55, color=f1_colors, edgecolor="#11111B")
    ax1.set_title("Figure 1: Total Cycles per Program", fontweight="bold", pad=8)
    ax1.set_ylabel("Total cycles")
    ax1.set_ylim(0, max(f1_vals) * 1.2)
    for b, v in zip(bars1, f1_vals):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + max(f1_vals) * 0.02, f"{v}", ha="center", va="bottom", fontweight="bold", fontsize=9)

    # Figure 2: Original against optimized version
    x2 = np.arange(2)
    w2 = 0.34
    orig_vals = [p2_res.cycles, p3_res.cycles]
    opt_vals = [p2_opt_res.cycles, p3_opt_res.cycles]
    b2_orig = ax2.bar(x2 - w2 / 2, orig_vals, w2, label="Original", color="#89B4FA", edgecolor="#11111B")
    b2_opt = ax2.bar(x2 + w2 / 2, opt_vals, w2, label="Optimized", color="#FAB387", edgecolor="#11111B")
    ax2.set_title("Figure 2: Original Against Optimized Version", fontweight="bold", pad=8)
    ax2.set_ylabel("Total cycles")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(["Program 2", "Program 3"])
    ax2.set_ylim(0, max(orig_vals + opt_vals) * 1.22)
    for b, v in list(zip(b2_orig, orig_vals)) + list(zip(b2_opt, opt_vals)):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + max(orig_vals) * 0.02, f"{v}", ha="center", va="bottom", fontweight="bold", fontsize=9)
    leg2 = ax2.legend(fontsize=8.5, facecolor=DARK_FIG, edgecolor=DARK_GRID)
    for t in leg2.get_texts():
        t.set_color(TXT_MAIN)

    # --- Row 1: Figure 3 (3 side-by-side pie charts) ---
    row1 = gridspec.GridSpecFromSubplotSpec(1, 3, subplot_spec=outer[1], wspace=0.25)
    for idx, pname in enumerate(["Program 1", "Program 2", "Program 3"]):
        axp = fig.add_subplot(row1[0, idx])
        axp.set_facecolor(DARK_AX)
        res = presets[pname][1]
        sorted_mix = sorted(res.mix.items(), key=lambda item: item[1], reverse=True)
        labels = [op for op, _ in sorted_mix]
        counts = np.array([cnt for _, cnt in sorted_mix])
        colors = [PALETTE[i % len(PALETTE)] for i in range(len(labels))]
        wedges, _texts, autotexts = axp.pie(
            counts,
            autopct=lambda p: f"{p:.0f}%" if p >= 5.0 else "",
            startangle=90,
            colors=colors,
            pctdistance=0.68,
            wedgeprops={"edgecolor": DARK_FIG, "linewidth": 1.2},
        )
        for at in autotexts:
            at.set_color("#11111B")
            at.set_fontweight("bold")
            at.set_fontsize(8)
        axp.set_title(f"Figure 3.{idx+1}: {pname} Mix", fontweight="bold", fontsize=9.5, color=TXT_MAIN, pad=4)
        legp = axp.legend(
            wedges, labels, loc="upper center", bbox_to_anchor=(0.5, -0.02),
            ncol=3, fontsize=7.5, frameon=False
        )
        for t in legp.get_texts():
            t.set_color(TXT_MUTED)

    # --- Row 2: Figure 4 (M = 1..5 line graph) & Figure 5 (CPI bar chart) ---
    row2 = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[2], wspace=0.22)
    ax4 = fig.add_subplot(row2[0, 0])
    ax5 = fig.add_subplot(row2[0, 1])
    _style_dark_axes(ax4)
    _style_dark_axes(ax5)

    m_vals = np.arange(1, 6)
    line_specs = [
        ("Program 1", "-o", "#89B4FA"),
        ("Program 2", "-o", "#FAB387"),
        ("Program 3", "-o", "#A6E3A1"),
        ("Program 2 (Opt)", "--o", "#FAB387"),
        ("Program 3 (Opt)", "--o", "#A6E3A1"),
    ]
    for pname, style, col in line_specs:
        prog = presets[pname][0]
        ys = [simulate(prog, spec, mem_cost_m=int(m)).cycles for m in m_vals]
        ax4.plot(m_vals, ys, style, color=col, linewidth=2.0, markersize=5.5, label=pname)

    ax4.set_title("Figure 4: Total Cycles as M Changes from 1 to 5", fontweight="bold", pad=8)
    ax4.set_xlabel("Memory cost M (cycles)")
    ax4.set_ylabel("Total cycles")
    ax4.set_xticks(m_vals)
    leg4 = ax4.legend(fontsize=8, loc="upper left", facecolor=DARK_FIG, edgecolor=DARK_GRID)
    for t in leg4.get_texts():
        t.set_color(TXT_MAIN)

    # Figure 5: Cycles per instruction (CPI)
    f5_labels = ["P1", "P2", "P2 opt", "P3", "P3 opt"]
    f5_vals = [p1_res.cpi, p2_res.cpi, p2_opt_res.cpi, p3_res.cpi, p3_opt_res.cpi]
    f5_colors = ["#89B4FA", "#FAB387", "#FAB387", "#A6E3A1", "#A6E3A1"]
    bars5 = ax5.bar(f5_labels, f5_vals, width=0.58, color=f5_colors, edgecolor="#11111B")
    ax5.set_title("Figure 5: Cycles per Instruction (CPI)", fontweight="bold", pad=8)
    ax5.set_ylabel("CPI")
    ax5.set_ylim(0, max(f5_vals) * 1.25)
    for b, v in zip(bars5, f5_vals):
        ax5.text(b.get_x() + b.get_width() / 2, b.get_height() + max(f5_vals) * 0.02, f"{v:.2f}", ha="center", va="bottom", fontweight="bold", fontsize=8.5)

    return fig


def build_custom_runs_figure(
    runs: list[tuple[str, AssembledProgram, SimulationResult]],
    spec: ProcessorSpec,
) -> plt.Figure:
    """
    Build a dark-themed 2x2 Matplotlib dashboard strictly for the user's custom / written codes.
    """
    plt.rcParams.update({"text.color": TXT_MAIN, "axes.edgecolor": DARK_GRID})
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.2), facecolor=DARK_FIG)
    fig.subplots_adjust(left=0.07, right=0.94, top=0.88, bottom=0.09, hspace=0.42, wspace=0.28)

    latest_label, _, latest_res = runs[-1]
    fig.suptitle(
        f"Custom Code Analytics  —  Latest: {latest_label}   "
        f"[Inst: {latest_res.instruction_count}  |  Cycles: {latest_res.cycles}  |  "
        f"CPI: {latest_res.cpi:.2f}  |  M: {spec.config.mem_cost_m}]",
        fontsize=12,
        fontweight="bold",
        color="#94E2D5",
        y=0.96,
    )

    labels = [lbl for lbl, _, _ in runs]
    x = np.arange(len(runs))
    single_bar_w = 0.42 if len(runs) == 1 else 0.62

    # 1. Total Clock Cycles
    ax1 = axes[0, 0]
    _style_dark_axes(ax1)
    bar_vals = np.array([res.cycles for _, _, res in runs])
    bar_colors = [PALETTE[i % len(PALETTE)] for i in range(len(runs))]
    bars = ax1.bar(x, bar_vals, width=single_bar_w, color=bar_colors, edgecolor="#11111B", linewidth=1.0)
    ax1.set_title("Total Clock Cycles (Custom Codes)", fontweight="bold", pad=10)
    ax1.set_ylabel("Clock Cycles")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=12 if len(runs) > 3 else 0)
    if len(runs) == 1:
        ax1.set_xlim(-0.7, 0.7)
    ax1.set_ylim(0, max(bar_vals) * 1.24 if max(bar_vals) > 0 else 10)
    for bar, val in zip(bars, bar_vals):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(bar_vals) * 0.03,
            f"{int(val)}",
            ha="center",
            va="bottom",
            fontweight="bold",
            color=TXT_MAIN,
            fontsize=9.5,
        )

    # 2. Instruction Mix Pie Chart (Latest Custom Run)
    ax2 = axes[0, 1]
    ax2.set_facecolor(DARK_AX)
    sorted_mix = sorted(latest_res.mix.items(), key=lambda item: item[1], reverse=True)
    if sorted_mix:
        mix_labels = [f"{op} ({cnt})" for op, cnt in sorted_mix]
        mix_counts = np.array([cnt for _, cnt in sorted_mix])
        pie_colors = [PALETTE[i % len(PALETTE)] for i in range(len(mix_labels))]
        _w, _t, autotexts = ax2.pie(
            mix_counts,
            labels=mix_labels,
            autopct=lambda p: f"{p:.1f}%" if p >= 3.0 else "",
            startangle=140,
            colors=pie_colors,
            pctdistance=0.72,
            wedgeprops={"edgecolor": DARK_FIG, "linewidth": 1.4},
            textprops={"color": TXT_MAIN, "fontsize": 8.5},
        )
        for at in autotexts:
            at.set_color("#11111B")
            at.set_fontweight("bold")
            at.set_fontsize(8)
    ax2.set_title(f"Instruction Mix — {latest_label}", fontweight="bold", pad=10, color=TXT_MAIN)

    # 3. Effect of Memory Speed (M = 1 to 5)
    ax3 = axes[1, 0]
    _style_dark_axes(ax3)
    m_values = np.arange(1, 6)
    markers = ["-o", "-s", "-^", "-D", "-v", "-P", "-*", "-X"]
    for idx, (lbl, prog, _) in enumerate(runs):
        cycles_vs_m = [simulate(prog, spec, mem_cost_m=int(m)).cycles for m in m_values]
        ax3.plot(
            m_values,
            cycles_vs_m,
            markers[idx % len(markers)],
            color=PALETTE[idx % len(PALETTE)],
            linewidth=2.2,
            markersize=6.5,
            label=lbl,
        )
    ax3.axvline(
        spec.config.mem_cost_m,
        color=TXT_MUTED,
        linestyle=":",
        linewidth=1.5,
        label=f"Current M = {spec.config.mem_cost_m}",
    )
    ax3.set_title("Effect of Memory Speed (M = 1 to 5)", fontweight="bold", pad=10)
    ax3.set_xlabel("Memory Access Cost M (cycles)")
    ax3.set_ylabel("Total Clock Cycles")
    ax3.set_xticks(m_values)
    leg3 = ax3.legend(fontsize=8, loc="upper left", facecolor=DARK_FIG, edgecolor=DARK_GRID)
    for t in leg3.get_texts():
        t.set_color(TXT_MAIN)

    # 4. Instructions Executed vs CPI
    ax4 = axes[1, 1]
    _style_dark_axes(ax4)
    inst_counts = np.array([res.instruction_count for _, _, res in runs])
    cpis = np.array([res.cpi for _, _, res in runs])

    width = 0.28 if len(runs) == 1 else 0.36
    b1 = ax4.bar(x - width / 2, inst_counts, width, label="Instructions", color="#94E2D5", edgecolor="#11111B")
    ax4_twin = ax4.twinx()
    b2 = ax4_twin.bar(x + width / 2, cpis, width, label="CPI", color="#CBA6F7", edgecolor="#11111B")

    ax4.set_title("Instructions Executed vs CPI", fontweight="bold", pad=10)
    ax4.set_xticks(x)
    ax4.set_xticklabels(labels, rotation=12 if len(runs) > 3 else 0)
    if len(runs) == 1:
        ax4.set_xlim(-0.7, 0.7)
    ax4.set_ylabel("Instructions", color="#94E2D5")
    ax4_twin.set_ylabel("CPI", color="#CBA6F7")
    ax4_twin.tick_params(colors="#CBA6F7", labelsize=8.5)
    for spine in ax4_twin.spines.values():
        spine.set_color(DARK_GRID)

    ax4.set_ylim(0, max(inst_counts) * 1.24 if max(inst_counts) > 0 else 10)
    ax4_twin.set_ylim(0, max(cpis) * 1.32 if max(cpis) > 0 else 3)

    for bar, val in zip(b1, inst_counts):
        ax4.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height(),
            f"{int(val)}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#94E2D5"
        )
    for bar, val in zip(b2, cpis):
        ax4_twin.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height(),
            f"{val:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#CBA6F7"
        )

    lines_1, labels_1 = ax4.get_legend_handles_labels()
    lines_2, labels_2 = ax4_twin.get_legend_handles_labels()
    leg4 = ax4.legend(lines_1 + lines_2, labels_1 + labels_2, loc="upper right", fontsize=8, facecolor=DARK_FIG, edgecolor=DARK_GRID)
    for t in leg4.get_texts():
        t.set_color(TXT_MAIN)

    return fig
