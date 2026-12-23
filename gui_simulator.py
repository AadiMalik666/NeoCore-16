"""
CSL-327 Professional 16-bit CPU Simulator & Assembler IDE (Tkinter + Matplotlib).
- Tab 1: CPU Simulator & Debugger (Assembly & DATA Editor, 2-Pass Listing, Trace, Registers/Flags/Memory)
- Tab 2: Preset Programs Comparison (Instruction Matrix Table + 5-Figure Comparison for P1, P2, P2 Opt, P3, P3 Opt)
- Tab 3: My Custom Code Analytics (Separate charts strictly for user-written / custom .asm programs)
"""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from assembler import AssembledProgram, assemble
from groups import GroupConfig, get_group_config
from processor import ProcessorSpec
from simulator import CPUSimulator, SimulationResult, simulate
from visualizer import build_custom_runs_figure, build_preset_comparison_figure

APP_NAME = "NeoCore-16"
APP_TAGLINE = "16-bit CPU Simulator & Assembler IDE"

ASM_DIR = Path(__file__).resolve().parent / "asm"
ASM_PROGRAMS = {
    "Program 1": ASM_DIR / "program1.asm",
    "Program 2": ASM_DIR / "program2.asm",
    "Program 2 (Opt)": ASM_DIR / "program2_optimized.asm",
    "Program 3": ASM_DIR / "program3.asm",
    "Program 3 (Opt)": ASM_DIR / "program3_optimized.asm",
    "Extra Demo": ASM_DIR / "extra_demo.asm",
}

BG_DARK = "#181825"
BG_PANEL = "#1E1E2E"
BG_CARD = "#262637"
BG_INPUT = "#313244"
FG_TEXT = "#CDD6F4"
FG_MUTED = "#9399B2"
ACCENT_BLUE = "#89B4FA"
ACCENT_GREEN = "#A6E3A1"
ACCENT_AMBER = "#F9E2AF"
ACCENT_RED = "#F38BA8"
ACCENT_TEAL = "#94E2D5"
BORDER = "#3B3D52"


class ProcessorSimulatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_NAME} — {APP_TAGLINE} (CSL-327)")
        self.geometry("1420x880")
        self.minsize(1180, 740)
        self.configure(bg=BG_DARK)

        self.cfg: GroupConfig = get_group_config(14)
        self.spec: ProcessorSpec = ProcessorSpec.from_group(self.cfg)
        self.assembled: AssembledProgram | None = None
        self.sim: CPUSimulator = CPUSimulator(self.spec)
        self.prev_regs: list[int] = [0] * 8

        # Separate state for Custom Code Analytics vs Preset Comparison
        self.custom_runs: list[tuple[str, AssembledProgram, SimulationResult]] = []
        self.custom_counter: int = 0

        self.preset_canvas: FigureCanvasTkAgg | None = None
        self.preset_toolbar: NavigationToolbar2Tk | None = None
        self.preset_fig: plt.Figure | None = None

        self.custom_canvas: FigureCanvasTkAgg | None = None
        self.custom_toolbar: NavigationToolbar2Tk | None = None
        self.custom_fig: plt.Figure | None = None

        self._configure_styles()
        self._build_ui()
        self._set_active_config(self.cfg)
        self._load_template("Program 1")
        self._refresh_preset_comparison()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=BG_PANEL, foreground=FG_TEXT, fieldbackground=BG_INPUT, bordercolor=BORDER)
        style.configure("TFrame", background=BG_PANEL)
        style.configure("TLabel", background=BG_PANEL, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.configure("TNotebook", background=BG_DARK, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG_CARD, foreground=FG_MUTED, padding=(14, 7), font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", BG_PANEL)], foreground=[("selected", ACCENT_BLUE)])

        style.configure("Treeview", background=BG_PANEL, foreground=FG_TEXT, fieldbackground=BG_PANEL, rowheight=22, font=("Consolas", 9), borderwidth=0)
        style.configure("Treeview.Heading", background=BG_CARD, foreground=ACCENT_BLUE, font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", "#3B4261")], foreground=[("selected", "#FFFFFF")])
        style.configure("TCombobox", fieldbackground=BG_INPUT, background=BG_CARD, foreground=FG_TEXT, arrowcolor=FG_TEXT)
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", BG_INPUT)],
            foreground=[("readonly", FG_TEXT)],
            selectbackground=[("readonly", BG_INPUT)],
            selectforeground=[("readonly", FG_TEXT)],
        )

    # ------------------------------------------------------------------ Layout
    def _build_ui(self) -> None:
        self._build_top_toolbar()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        self.tab_sim = ttk.Frame(self.notebook)
        self.tab_presets = ttk.Frame(self.notebook)
        self.tab_custom = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_sim, text="  CPU Simulator & Debugger  ")
        self.notebook.add(self.tab_presets, text="  Preset Programs Comparison (P1-P3)  ")
        self.notebook.add(self.tab_custom, text="  My Custom Code Analytics  ")

        self._build_sim_tab()
        self._build_presets_tab()
        self._build_custom_tab()
        self._build_status_bar()

    def _build_top_toolbar(self) -> None:
        bar = tk.Frame(self, bg=BG_DARK, pady=6, padx=10)
        bar.pack(fill="x")

        tk.Label(bar, text=APP_NAME.upper(), bg=BG_DARK, fg=ACCENT_BLUE, font=("Segoe UI", 13, "bold")).pack(
            side="left", padx=(0, 6)
        )
        tk.Label(bar, text=APP_TAGLINE, bg=BG_DARK, fg=FG_MUTED, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 14)
        )

        self.badge_var = tk.StringVar()
        tk.Label(
            bar, textvariable=self.badge_var, bg=BG_CARD, fg=ACCENT_TEAL,
            font=("Consolas", 9, "bold"), padx=8, pady=3
        ).pack(side="left", padx=(0, 14))

        tk.Label(bar, text="Program:", bg=BG_DARK, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="left")
        self.template_var = tk.StringVar(value="Program 1")
        tpl_combo = ttk.Combobox(
            bar,
            textvariable=self.template_var,
            values=["Program 1", "Program 2", "Program 2 (Opt)", "Program 3", "Program 3 (Opt)", "Extra Demo", "Blank / Custom"],
            state="readonly",
            width=16,
        )
        tpl_combo.pack(side="left", padx=4)
        tpl_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_template(self.template_var.get()))

        ctrl = tk.Frame(bar, bg=BG_DARK)
        ctrl.pack(side="right")
        self._make_btn(ctrl, "Assemble", self._assemble_current, "#2B4C7E", "#FFFFFF").pack(side="left", padx=3)
        self._make_btn(ctrl, "Run", self._run_all, "#2D6A4F", "#FFFFFF").pack(side="left", padx=3)
        self._make_btn(ctrl, "Step", self._step_once, "#9C6615", "#FFFFFF").pack(side="left", padx=3)
        self._make_btn(ctrl, "Reset", self._reset_cpu, BG_CARD, FG_TEXT).pack(side="left", padx=3)
        self._make_btn(ctrl, "+ Pin to Custom Charts", self._pin_current_to_custom, "#4A3B69", ACCENT_TEAL).pack(
            side="left", padx=(10, 3)
        )
        self._make_btn(ctrl, "Opcode Table", self._open_opcode_dialog, BG_CARD, ACCENT_AMBER).pack(side="left", padx=3)

    def _make_btn(self, parent, text: str, cmd, bg: str, fg: str) -> tk.Button:
        return tk.Button(
            parent, text=text, command=cmd, bg=bg, fg=fg,
            activebackground=BORDER, activeforeground="#FFFFFF",
            relief="flat", bd=0, padx=10, pady=4, font=("Segoe UI", 9, "bold"), cursor="hand2"
        )

    # --- Tab 1: Simulator ---
    def _build_sim_tab(self) -> None:
        paned = ttk.PanedWindow(self.tab_sim, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=6, pady=6)

        # Left: Editor
        left = ttk.Frame(paned, padding=4)
        paned.add(left, weight=3)

        ed_hdr = tk.Frame(left, bg=BG_CARD, padx=8, pady=5)
        ed_hdr.pack(fill="x")
        tk.Label(ed_hdr, text="ASSEMBLY & DATA EDITOR", bg=BG_CARD, fg=ACCENT_BLUE, font=("Segoe UI", 9, "bold")).pack(side="left")
        self._make_btn(ed_hdr, "Open...", self._open_asm_file, BG_INPUT, FG_TEXT).pack(side="right", padx=(4, 0))
        self._make_btn(ed_hdr, "Save...", self._save_asm_file, BG_INPUT, FG_TEXT).pack(side="right")

        ed_body = tk.Frame(left, bg=BG_PANEL)
        ed_body.pack(fill="both", expand=True)

        self.line_numbers = tk.Text(
            ed_body, width=4, padx=4, pady=6, takefocus=0, border=0,
            background=BG_CARD, foreground=FG_MUTED, state="disabled", font=("Consolas", 10)
        )
        self.line_numbers.pack(side="left", fill="y")

        self.editor = tk.Text(
            ed_body, font=("Consolas", 10), undo=True, wrap="none",
            bg=BG_PANEL, fg=FG_TEXT, insertbackground=ACCENT_BLUE,
            selectbackground="#3B4261", border=0, padx=6, pady=6
        )
        ed_scroll_y = ttk.Scrollbar(ed_body, orient="vertical", command=self._on_editor_scroll)
        self.editor.configure(yscrollcommand=ed_scroll_y.set)
        self.editor.pack(side="left", fill="both", expand=True)
        ed_scroll_y.pack(side="right", fill="y")
        self.editor.bind("<KeyRelease>", lambda _e: self._update_line_numbers())

        data_bar = tk.Frame(left, bg=BG_CARD, padx=8, pady=6)
        data_bar.pack(fill="x", pady=(4, 0))
        tk.Label(data_bar, text="Quick DATA @128:", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(side="left")
        self.quick_data_var = tk.StringVar()
        tk.Entry(
            data_bar, textvariable=self.quick_data_var, bg=BG_INPUT, fg=FG_TEXT,
            insertbackground=ACCENT_BLUE, relief="flat", font=("Consolas", 9)
        ).pack(side="left", fill="x", expand=True, padx=6)
        self._make_btn(data_bar, "Apply & Assemble", self._apply_quick_data, "#2B4C7E", "#FFFFFF").pack(side="right")

        # Center: Listing & Trace
        mid = ttk.Frame(paned, padding=4)
        paned.add(mid, weight=4)

        list_hdr = tk.Frame(mid, bg=BG_CARD, padx=8, pady=5)
        list_hdr.pack(fill="x")
        tk.Label(list_hdr, text="2-PASS MACHINE CODE LISTING", bg=BG_CARD, fg=ACCENT_BLUE, font=("Segoe UI", 9, "bold")).pack(side="left")

        list_wrap = tk.Frame(mid, bg=BG_PANEL)
        list_wrap.pack(fill="both", expand=True, pady=(0, 6))
        self.listing_tree = ttk.Treeview(
            list_wrap, columns=("addr", "hex", "bin", "src"), show="headings", height=10
        )
        for col, text, w in [("addr", "Addr", 50), ("hex", "Hex", 60), ("bin", "16-bit Word", 140), ("src", "Source", 240)]:
            self.listing_tree.heading(col, text=text)
            self.listing_tree.column(col, width=w, anchor="w" if col == "src" else "center")
        l_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.listing_tree.yview)
        self.listing_tree.configure(yscrollcommand=l_scroll.set)
        self.listing_tree.pack(side="left", fill="both", expand=True)
        l_scroll.pack(side="right", fill="y")

        trace_hdr = tk.Frame(mid, bg=BG_CARD, padx=8, pady=5)
        trace_hdr.pack(fill="x")
        tk.Label(trace_hdr, text="EXECUTION TRACE", bg=BG_CARD, fg=ACCENT_BLUE, font=("Segoe UI", 9, "bold")).pack(side="left")

        trace_wrap = tk.Frame(mid, bg=BG_PANEL)
        trace_wrap.pack(fill="both", expand=True)
        t_cols = ("step", "pc", "ir", "action", "regs", "zn", "cyc")
        self.trace_tree = ttk.Treeview(trace_wrap, columns=t_cols, show="headings", height=12)
        for col, text, w in [
            ("step", "#", 40), ("pc", "PC", 40), ("ir", "IR", 55),
            ("action", "Action", 175), ("regs", "R0-R3", 120), ("zn", "Z/N", 42), ("cyc", "Cyc", 42),
        ]:
            self.trace_tree.heading(col, text=text)
            self.trace_tree.column(col, width=w, anchor="w" if col in ("action", "regs") else "center")
        t_scroll = ttk.Scrollbar(trace_wrap, orient="vertical", command=self.trace_tree.yview)
        self.trace_tree.configure(yscrollcommand=t_scroll.set)
        self.trace_tree.pack(side="left", fill="both", expand=True)
        t_scroll.pack(side="right", fill="y")

        # Right: Hardware State
        right = ttk.Frame(paned, padding=4)
        paned.add(right, weight=3)

        reg_hdr = tk.Frame(right, bg=BG_CARD, padx=8, pady=5)
        reg_hdr.pack(fill="x")
        tk.Label(reg_hdr, text="CPU REGISTERS & FLAGS", bg=BG_CARD, fg=ACCENT_BLUE, font=("Segoe UI", 9, "bold")).pack(side="left")

        reg_grid = tk.Frame(right, bg=BG_PANEL, pady=6, padx=4)
        reg_grid.pack(fill="x")
        self.reg_value_labels: list[tk.Label] = []
        self.reg_cards: list[tk.Frame] = []
        for i in range(8):
            r, c = divmod(i, 2)
            card = tk.Frame(reg_grid, bg=BG_CARD, padx=8, pady=4, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=r, column=c, sticky="nsew", padx=3, pady=3)
            reg_grid.columnconfigure(c, weight=1)
            tk.Label(card, text=f"R{i}", bg=BG_CARD, fg=ACCENT_BLUE, font=("Consolas", 9, "bold")).pack(side="left")
            val_lbl = tk.Label(card, text="0  (0x0000)", bg=BG_CARD, fg=FG_TEXT, font=("Consolas", 9))
            val_lbl.pack(side="right")
            self.reg_cards.append(card)
            self.reg_value_labels.append(val_lbl)

        cu_row = tk.Frame(right, bg=BG_PANEL, padx=4, pady=2)
        cu_row.pack(fill="x")
        self.pc_lbl = self._make_pill(cu_row, "PC: 0x00", ACCENT_TEAL)
        self.ir_lbl = self._make_pill(cu_row, "IR: 0x0000", ACCENT_AMBER)
        self.z_lbl = self._make_pill(cu_row, "Z: 0", FG_MUTED)
        self.n_lbl = self._make_pill(cu_row, "N: 0", FG_MUTED)

        perf_row = tk.Frame(right, bg=BG_PANEL, padx=4, pady=6)
        perf_row.pack(fill="x")
        self.metric_vals: dict[str, tk.Label] = {}
        for idx, (key, title) in enumerate([("inst", "INSTRUCTIONS"), ("cyc", "CYCLES"), ("cpi", "CPI"), ("mem", "MEM ACCESS")]):
            mc = tk.Frame(perf_row, bg=BG_CARD, padx=6, pady=4, highlightbackground=BORDER, highlightthickness=1)
            mc.grid(row=0, column=idx, sticky="nsew", padx=2)
            perf_row.columnconfigure(idx, weight=1)
            tk.Label(mc, text=title, bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 7, "bold")).pack()
            vl = tk.Label(mc, text="0", bg=BG_CARD, fg=ACCENT_GREEN, font=("Consolas", 11, "bold"))
            vl.pack()
            self.metric_vals[key] = vl

        mem_hdr = tk.Frame(right, bg=BG_CARD, padx=8, pady=5)
        mem_hdr.pack(fill="x", pady=(4, 0))
        tk.Label(mem_hdr, text="MEMORY (256 x 16-BIT)", bg=BG_CARD, fg=ACCENT_BLUE, font=("Segoe UI", 9, "bold")).pack(side="left")
        self.show_all_mem_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            mem_hdr, text="Show All 256", variable=self.show_all_mem_var,
            command=self._refresh_memory_view, bg=BG_CARD, fg=FG_TEXT,
            selectcolor=BG_INPUT, activebackground=BG_CARD, activeforeground=FG_TEXT, font=("Segoe UI", 8)
        ).pack(side="right")

        mem_wrap = tk.Frame(right, bg=BG_PANEL)
        mem_wrap.pack(fill="both", expand=True)
        self.mem_tree = ttk.Treeview(mem_wrap, columns=("addr", "dec", "hex", "region"), show="headings", height=10)
        for col, text, w in [("addr", "Addr", 50), ("dec", "Dec", 70), ("hex", "Hex", 68), ("region", "Region", 90)]:
            self.mem_tree.heading(col, text=text)
            self.mem_tree.column(col, width=w, anchor="center")
        m_scroll = ttk.Scrollbar(mem_wrap, orient="vertical", command=self.mem_tree.yview)
        self.mem_tree.configure(yscrollcommand=m_scroll.set)
        self.mem_tree.pack(side="left", fill="both", expand=True)
        m_scroll.pack(side="right", fill="y")

    def _make_pill(self, parent, text: str, fg: str) -> tk.Label:
        lbl = tk.Label(
            parent, text=text, bg=BG_CARD, fg=fg, font=("Consolas", 9, "bold"),
            padx=8, pady=3, highlightbackground=BORDER, highlightthickness=1
        )
        lbl.pack(side="left", expand=True, fill="x", padx=2)
        return lbl

    # --- Tab 2: Preset Programs Comparison (P1, P2, P2 Opt, P3, P3 Opt) ---
    def _build_presets_tab(self) -> None:
        bar = tk.Frame(self.tab_presets, bg=BG_CARD, padx=10, pady=8)
        bar.pack(fill="x")
        self._make_btn(bar, "Refresh Preset Comparison (asm/*.asm)", self._refresh_preset_comparison, "#2B4C7E", "#FFFFFF").pack(
            side="left", padx=(0, 8)
        )
        self._make_btn(bar, "Save Preset Charts PNG...", lambda: self._save_fig_dialog(self.preset_fig, "preset_comparison.png"), "#2D6A4F", "#FFFFFF").pack(
            side="left"
        )
        self.preset_summary_var = tk.StringVar(value="Comparing hardcoded asm/ programs (P1, P2, P2 Opt, P3, P3 Opt).")
        tk.Label(bar, textvariable=self.preset_summary_var, bg=BG_CARD, fg=ACCENT_TEAL, font=("Consolas", 9)).pack(
            side="left", padx=14
        )

        # Instruction execution count matrix table (top)
        tbl_wrap = tk.Frame(self.tab_presets, bg=BG_PANEL, padx=8, pady=4)
        tbl_wrap.pack(fill="x")
        inst_cols = ["prog"] + self.spec.all_instructions
        self.matrix_tree = ttk.Treeview(tbl_wrap, columns=inst_cols, show="headings", height=6)
        self.matrix_tree.heading("prog", text="Program")
        self.matrix_tree.column("prog", width=130, anchor="w")
        for inst in self.spec.all_instructions:
            self.matrix_tree.heading(inst, text=inst)
            self.matrix_tree.column(inst, width=48, anchor="center")
        self.matrix_tree.pack(fill="x")

        # Scrollable canvas container for the 5-figure chart
        scroll_outer = tk.Frame(self.tab_presets, bg=BG_PANEL)
        scroll_outer.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        self.preset_scroll_canvas = tk.Canvas(scroll_outer, bg=BG_PANEL, highlightthickness=0)
        vbar = ttk.Scrollbar(scroll_outer, orient="vertical", command=self.preset_scroll_canvas.yview)
        self.preset_scroll_canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side="right", fill="y")
        self.preset_scroll_canvas.pack(side="left", fill="both", expand=True)

        self.preset_chart_frame = tk.Frame(self.preset_scroll_canvas, bg=BG_PANEL)
        self.preset_scroll_win = self.preset_scroll_canvas.create_window((0, 0), window=self.preset_chart_frame, anchor="nw")
        self.preset_chart_frame.bind(
            "<Configure>",
            lambda _e: self.preset_scroll_canvas.configure(scrollregion=self.preset_scroll_canvas.bbox("all")),
        )
        self.preset_scroll_canvas.bind(
            "<Configure>",
            lambda e: self.preset_scroll_canvas.itemconfig(self.preset_scroll_win, width=e.width),
        )

    # --- Tab 3: My Custom Code Analytics ---
    def _build_custom_tab(self) -> None:
        bar = tk.Frame(self.tab_custom, bg=BG_CARD, padx=10, pady=8)
        bar.pack(fill="x")
        self._make_btn(bar, "+ Add Current Editor Code", self._pin_current_to_custom, "#2B4C7E", "#FFFFFF").pack(
            side="left", padx=(0, 6)
        )
        self._make_btn(bar, "Add .asm File(s)...", self._add_custom_asm_files, "#4A3B69", ACCENT_TEAL).pack(
            side="left", padx=(0, 6)
        )
        self._make_btn(bar, "Clear Custom Runs", self._clear_custom_runs, BG_INPUT, FG_TEXT).pack(
            side="left", padx=(0, 6)
        )
        self._make_btn(bar, "Save Custom Charts PNG...", lambda: self._save_fig_dialog(self.custom_fig, "custom_analytics.png"), "#2D6A4F", "#FFFFFF").pack(
            side="left"
        )
        self.custom_summary_var = tk.StringVar(
            value="Write & Run custom code in the Simulator (or add .asm files) to compare your own programs here."
        )
        tk.Label(bar, textvariable=self.custom_summary_var, bg=BG_CARD, fg=ACCENT_TEAL, font=("Consolas", 9)).pack(
            side="left", padx=14
        )

        self.custom_chart_container = tk.Frame(self.tab_custom, bg=BG_PANEL)
        self.custom_chart_container.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_status_bar(self) -> None:
        sb = tk.Frame(self, bg=BG_DARK, padx=10, pady=4)
        sb.pack(fill="x")
        self.status_var = tk.StringVar(value="Ready.")
        tk.Label(sb, textvariable=self.status_var, bg=BG_DARK, fg=FG_MUTED, font=("Consolas", 9)).pack(side="left")

    # ------------------------------------------------------------------ Editor Helpers
    def _on_editor_scroll(self, *args) -> None:
        self.editor.yview(*args)
        self.line_numbers.yview(*args)

    def _update_line_numbers(self) -> None:
        lines = int(self.editor.index("end-1c").split(".")[0])
        nums = "\n".join(str(i) for i in range(1, lines + 1))
        self.line_numbers.config(state="normal")
        self.line_numbers.delete("1.0", "end")
        self.line_numbers.insert("1.0", nums)
        self.line_numbers.config(state="disabled")

    def _apply_quick_data(self) -> None:
        vals = self.quick_data_var.get().strip()
        if not vals:
            return
        src = self.editor.get("1.0", "end")
        lines = src.splitlines()
        new_line = f"DATA 128: {vals}"
        replaced = False
        for i, ln in enumerate(lines):
            if ln.strip().upper().startswith("DATA "):
                lines[i] = new_line
                replaced = True
                break
        if not replaced:
            lines.insert(0, new_line)
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", "\n".join(lines) + "\n")
        self._update_line_numbers()
        self._assemble_current()

    # ------------------------------------------------------------------ Config & Dialogs
    def _set_active_config(self, cfg: GroupConfig) -> None:
        self.cfg = cfg
        self.spec = ProcessorSpec.from_group(cfg)
        self.sim = CPUSimulator(self.spec)
        self.badge_var.set(
            f"K=0x{cfg.k:X}  Extra={cfg.extra_mnemonic}  Self={cfg.self_mnemonic}  N={cfg.loop_n}  M={cfg.mem_cost_m}"
        )

    def _open_opcode_dialog(self) -> None:
        win = tk.Toplevel(self)
        win.title(f"16-Instruction Opcode Table (K=0x{self.cfg.k:X})")
        win.geometry("760x440")
        win.configure(bg=BG_PANEL)

        cols = ("idx", "mnemonic", "hex", "bin", "format", "flags", "role")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=16)
        for col, text, w in [
            ("idx", "#", 40), ("mnemonic", "Mnemonic", 90), ("hex", "Hex", 65),
            ("bin", "Binary", 80), ("format", "Format", 120), ("flags", "Flags", 65), ("role", "Role", 260)
        ]:
            tree.heading(col, text=text)
            tree.column(col, width=w, anchor="w" if col in ("mnemonic", "format", "role") else "center")

        for idx, name in enumerate(self.spec.all_instructions):
            code = self.spec.opcodes[name]
            fmt = self.spec.formats[name]
            fl = "Z, N" if name in self.spec.flag_updaters else "-"
            role = "Mandatory"
            if idx == 14:
                role = f"Extra: {self.cfg.extra_desc}"
            elif idx == 15:
                role = "Self-Designed: rd = rd + 1 (1 cyc)"
            tree.insert("", "end", values=(idx, name, f"0x{code:X}", f"{code:04b}", fmt, fl, role))
        tree.pack(fill="both", expand=True, padx=10, pady=10)

    # ------------------------------------------------------------------ Simulation
    def _load_template(self, name: str) -> None:
        self.template_var.set(name)
        if name in ASM_PROGRAMS and ASM_PROGRAMS[name].exists():
            code = ASM_PROGRAMS[name].read_text(encoding="utf-8")
        else:
            code = "; Custom Assembly Program\nDATA 128: 10, 20\n    LD R1, 128\n    LD R2, 129\n    ADD R1, R2\n    ST R1, 200\n    HLT\n"

        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", code)
        self._update_line_numbers()

        data_vals = ""
        for ln in code.splitlines():
            if ln.strip().upper().startswith("DATA ") and ":" in ln:
                data_vals = ln.split(":", 1)[1].strip()
                break
        self.quick_data_var.set(data_vals)
        self._assemble_current()

    def _open_asm_file(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Assembly / Text", "*.asm *.txt"), ("All Files", "*.*")])
        if path:
            self.template_var.set("Blank / Custom")
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", Path(path).read_text(encoding="utf-8"))
            self._update_line_numbers()
            self._assemble_current()

    def _save_asm_file(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".asm", filetypes=[("Assembly", "*.asm"), ("Text", "*.txt")])
        if path:
            Path(path).write_text(self.editor.get("1.0", "end"), encoding="utf-8")
            self.status_var.set(f"Saved assembly to {path}")

    def _assemble_current(self) -> bool:
        src = self.editor.get("1.0", "end")
        prog_name = self.template_var.get()
        try:
            self.assembled = assemble(src, self.spec, name=prog_name)
        except Exception as exc:
            self.status_var.set(f"Assembly Error: {exc}")
            messagebox.showerror("Assembly Error", str(exc))
            return False

        for item in self.listing_tree.get_children():
            self.listing_tree.delete(item)
        for addr, word, line in self.assembled.listing:
            bstr = f"{word:016b}"
            grouped_bin = f"{bstr[0:4]} {bstr[4:8]} {bstr[8:12]} {bstr[12:16]}"
            self.listing_tree.insert("", "end", iid=str(addr), values=(f"{addr:02X}", f"{word:04X}", grouped_bin, line))

        self._reset_cpu()
        self.status_var.set(
            f"Assembled '{prog_name}' ({len(self.assembled.words)} words, {len(self.assembled.data_init)} DATA values)."
        )
        return True

    def _reset_cpu(self) -> None:
        if self.assembled is None:
            return
        self.sim = CPUSimulator(self.spec)
        self.sim.load(self.assembled)
        self.prev_regs = [0] * 8
        for item in self.trace_tree.get_children():
            self.trace_tree.delete(item)
        self._refresh_cpu_widgets()
        self.status_var.set("CPU reset. Ready to Run or Step.")

    def _step_once(self) -> None:
        if self.assembled is None and not self._assemble_current():
            return
        if self.sim.halted:
            self.status_var.set("CPU halted (HLT). Click Reset to run again.")
            return
        try:
            self.prev_regs = list(self.sim.registers)
            entry = self.sim.step()
            if entry is not None:
                self._append_trace_row(entry)
                self._refresh_cpu_widgets()
                if self.sim.halted and self.template_var.get() == "Blank / Custom":
                    self._record_custom_run(self.assembled, self.sim.to_result())
                self.status_var.set(
                    f"Halted ({self.sim.instruction_count} inst, {self.sim.cycles} cyc)."
                    if self.sim.halted
                    else f"Step {entry.step}: {entry.action}"
                )
        except Exception as exc:
            messagebox.showerror("Simulation Error", str(exc))

    def _run_all(self) -> None:
        if not self._assemble_current():
            return
        try:
            self.prev_regs = [0] * 8
            res = self.sim.run()
            for item in self.trace_tree.get_children():
                self.trace_tree.delete(item)
            for entry in res.trace:
                self._append_trace_row(entry)
            self._refresh_cpu_widgets()

            if self.template_var.get() == "Blank / Custom" and self.assembled is not None:
                self._record_custom_run(self.assembled, res)

            self.status_var.set(
                f"Completed '{res.program_name}': {res.instruction_count} instructions, "
                f"{res.cycles} cycles, CPI = {res.cpi:.2f}, MemAcc = {res.memory_accesses}"
            )
        except Exception as exc:
            messagebox.showerror("Simulation Error", str(exc))

    def _append_trace_row(self, t) -> None:
        regs_str = " ".join(str(r) for r in t.registers[:4])
        self.trace_tree.insert(
            "", "end",
            values=(t.step, f"{t.pc:02X}", f"{t.ir:04X}", t.action, regs_str, f"{t.z_flag}/{t.n_flag}", t.total_cycles),
        )
        children = self.trace_tree.get_children()
        if children:
            self.trace_tree.see(children[-1])

    def _refresh_cpu_widgets(self) -> None:
        for i, val in enumerate(self.sim.registers):
            changed = val != self.prev_regs[i]
            self.reg_value_labels[i].config(
                text=f"{val}  (0x{val:04X})",
                fg=ACCENT_GREEN if changed else FG_TEXT,
            )
            self.reg_cards[i].config(highlightbackground=ACCENT_GREEN if changed else BORDER)

        self.pc_lbl.config(text=f"PC: 0x{self.sim.pc:02X}")
        self.ir_lbl.config(text=f"IR: 0x{self.sim.ir:04X}")
        self.z_lbl.config(text=f"Z: {self.sim.flags['Z']}", fg=ACCENT_GREEN if self.sim.flags["Z"] else FG_MUTED)
        self.n_lbl.config(text=f"N: {self.sim.flags['N']}", fg=ACCENT_RED if self.sim.flags["N"] else FG_MUTED)

        cpi = self.sim.cycles / self.sim.instruction_count if self.sim.instruction_count else 0.0
        self.metric_vals["inst"].config(text=str(self.sim.instruction_count))
        self.metric_vals["cyc"].config(text=str(self.sim.cycles))
        self.metric_vals["cpi"].config(text=f"{cpi:.2f}")
        self.metric_vals["mem"].config(text=str(self.sim.memory_accesses))

        pc_iid = str(self.sim.pc)
        if not self.sim.halted and self.listing_tree.exists(pc_iid):
            self.listing_tree.selection_set(pc_iid)
            self.listing_tree.see(pc_iid)
        self._refresh_memory_view()

    def _refresh_memory_view(self) -> None:
        for item in self.mem_tree.get_children():
            self.mem_tree.delete(item)
        show_all = self.show_all_mem_var.get()
        prog_len = len(self.assembled.words) if self.assembled else 0
        for addr, val in enumerate(self.sim.memory):
            if show_all or (addr >= 128 and val != 0) or addr in (200, 201, 210, 211, 250, 251):
                region = "Code" if addr < prog_len else ("Data/Out" if addr >= 128 else "Unused")
                self.mem_tree.insert("", "end", values=(addr, val, f"0x{val:04X}", region))

    # ------------------------------------------------------------------ Tab 2: Preset Comparison
    def _refresh_preset_comparison(self) -> None:
        preset_keys = ["Program 1", "Program 2", "Program 2 (Opt)", "Program 3", "Program 3 (Opt)"]
        presets: dict[str, tuple[AssembledProgram, SimulationResult]] = {}
        for k in preset_keys:
            path = ASM_PROGRAMS[k]
            prog = assemble(path.read_text(encoding="utf-8"), self.spec, name=k)
            res = simulate(prog, self.spec)
            presets[k] = (prog, res)

        # Populate Instruction Matrix Table (including Extra Demo if present)
        for item in self.matrix_tree.get_children():
            self.matrix_tree.delete(item)
        matrix_rows = list(presets.items())
        if ASM_PROGRAMS["Extra Demo"].exists():
            d_prog = assemble(ASM_PROGRAMS["Extra Demo"].read_text(encoding="utf-8"), self.spec, name="Extra Demo")
            matrix_rows.append(("Extra Demo", (d_prog, simulate(d_prog, self.spec))))

        for pname, (_, res) in matrix_rows:
            row_vals = [pname] + [str(res.mix[op]) if res.mix.get(op, 0) > 0 else "-" for op in self.spec.all_instructions]
            self.matrix_tree.insert("", "end", values=row_vals)

        if self.preset_canvas is not None:
            self.preset_canvas.get_tk_widget().destroy()
        if self.preset_toolbar is not None:
            self.preset_toolbar.destroy()
        if self.preset_fig is not None:
            plt.close(self.preset_fig)

        self.preset_fig = build_preset_comparison_figure(presets, self.spec)
        self.preset_canvas = FigureCanvasTkAgg(self.preset_fig, master=self.preset_chart_frame)
        self.preset_canvas.draw()
        self.preset_toolbar = NavigationToolbar2Tk(self.preset_canvas, self.preset_chart_frame)
        self.preset_toolbar.config(background=BG_CARD)
        self.preset_toolbar._message_label.config(background=BG_CARD, foreground=FG_TEXT)
        self.preset_toolbar.update()
        self.preset_canvas.get_tk_widget().pack(fill="both", expand=True)

        self.preset_summary_var.set(
            f"P1: {presets['Program 1'][1].cycles}c  |  "
            f"P2: {presets['Program 2'][1].cycles}c -> {presets['Program 2 (Opt)'][1].cycles}c  |  "
            f"P3: {presets['Program 3'][1].cycles}c -> {presets['Program 3 (Opt)'][1].cycles}c"
        )

    # ------------------------------------------------------------------ Tab 3: Custom Code Analytics
    def _record_custom_run(self, prog: AssembledProgram, res: SimulationResult, custom_label: str | None = None) -> None:
        self.custom_counter += 1
        base = custom_label or prog.name.replace("Blank / Custom", "Custom")
        label = f"#{self.custom_counter} {base}"
        self.custom_runs.append((label, prog, res))
        if len(self.custom_runs) > 8:
            self.custom_runs = self.custom_runs[-8:]
        self._plot_custom_runs()

    def _pin_current_to_custom(self) -> None:
        if not self._assemble_current():
            return
        res = simulate(self.assembled, self.spec)
        self._record_custom_run(self.assembled, res)
        self.notebook.select(self.tab_custom)

    def _add_custom_asm_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select Custom .asm Files to Compare",
            filetypes=[("Assembly / Text", "*.asm *.txt"), ("All Files", "*.*")],
        )
        if not paths:
            return
        for p_str in paths:
            p = Path(p_str)
            try:
                prog = assemble(p.read_text(encoding="utf-8"), self.spec, name=p.stem)
                res = simulate(prog, self.spec)
                self._record_custom_run(prog, res, custom_label=p.stem)
            except Exception as exc:
                messagebox.showerror("ASM Error", f"{p.name}: {exc}")

    def _clear_custom_runs(self) -> None:
        self.custom_runs.clear()
        self.custom_counter = 0
        if self.custom_canvas is not None:
            self.custom_canvas.get_tk_widget().destroy()
            self.custom_canvas = None
        if self.custom_toolbar is not None:
            self.custom_toolbar.destroy()
            self.custom_toolbar = None
        if self.custom_fig is not None:
            plt.close(self.custom_fig)
            self.custom_fig = None
        self.custom_summary_var.set("Custom runs cleared. Write & Run code or add .asm files to compare.")

    def _plot_custom_runs(self) -> None:
        if not self.custom_runs:
            return
        if self.custom_canvas is not None:
            self.custom_canvas.get_tk_widget().destroy()
        if self.custom_toolbar is not None:
            self.custom_toolbar.destroy()
        if self.custom_fig is not None:
            plt.close(self.custom_fig)

        self.custom_fig = build_custom_runs_figure(self.custom_runs, self.spec)
        self.custom_canvas = FigureCanvasTkAgg(self.custom_fig, master=self.custom_chart_container)
        self.custom_canvas.draw()
        self.custom_toolbar = NavigationToolbar2Tk(self.custom_canvas, self.custom_chart_container)
        self.custom_toolbar.config(background=BG_CARD)
        self.custom_toolbar._message_label.config(background=BG_CARD, foreground=FG_TEXT)
        self.custom_toolbar.update()
        self.custom_canvas.get_tk_widget().pack(fill="both", expand=True)

        latest_lbl, _, latest_res = self.custom_runs[-1]
        self.custom_summary_var.set(
            f"Comparing {len(self.custom_runs)} custom run(s) | Latest ({latest_lbl}): "
            f"{latest_res.instruction_count} inst, {latest_res.cycles} cyc, CPI={latest_res.cpi:.2f}"
        )

    def _save_fig_dialog(self, fig: plt.Figure | None, default_name: str) -> None:
        if fig is None:
            messagebox.showinfo("Nothing to Save", "No charts generated yet.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Matplotlib Charts",
            defaultextension=".png",
            initialfile=default_name,
            filetypes=[("PNG Image", "*.png")],
        )
        if path:
            fig.savefig(path, dpi=160, facecolor=BG_DARK)
            messagebox.showinfo("Saved", f"Charts saved to:\n{path}")


if __name__ == "__main__":
    print(f"Starting {APP_NAME} — {APP_TAGLINE}")
    app = ProcessorSimulatorApp()
    app.mainloop()
