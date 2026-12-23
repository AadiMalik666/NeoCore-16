# CSL-327 Custom 16-bit CPU Simulator & Assembler

Interactive dark-themed 16-bit CPU simulator, two-pass assembler, and Matplotlib performance analyzer built for the **CSL-327 Computer Architecture Lab** project brief.

## Project Files
- [gui_simulator.py](gui_simulator.py) — Main interactive CPU simulator & debugger IDE with embedded Matplotlib charts.
- [asm/](asm) — Original assembly source files (`program1.asm`, `program2.asm`, `program3.asm`, `program3_optimized.asm`, `extra_demo.asm`) used as the backend programs.
- [processor.py](processor.py) — 16-bit ISA definition (8 registers `R0–R7`, `PC`, `IR`, 256 memory words, `Z/N` flags, opcode table, cycle costs, and self-designed `INC rd`).
- [groups.py](groups.py) — Group parameter calculator (`a`, `b`, `T`, `K`, extra instruction, `N`, `M`).
- [assembler.py](assembler.py) — Two-pass assembler (comment stripping, `DATA` directive, label resolution, 16-bit machine code listing).
- [simulator.py](simulator.py) — Fetch-decode-execute CPU simulator supporting single-step debugging and full runs.
- [visualizer.py](visualizer.py) — Dark-themed Matplotlib + NumPy performance dashboard.

## Run
```powershell
python gui_simulator.py
```

## Team
Built by Abdul Ahad Razaq as an CSL-327 Computer Architecture Lab project at Bahria University, Islamabad.
