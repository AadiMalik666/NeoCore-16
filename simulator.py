"""
16-bit CPU Simulator: fetches, decodes, and executes machine code from memory,
tracks registers, memory, Z/N flags, step-by-step trace, and performance metrics.
Supports both single-step execution (for interactive GUI debugging) and full runs.
"""

from dataclasses import dataclass, field
from assembler import AssembledProgram
from processor import ProcessorSpec


@dataclass
class TraceStep:
    step: int
    pc: int
    ir: int
    op: str
    action: str
    registers: list[int]
    z_flag: int
    n_flag: int
    total_cycles: int


@dataclass
class SimulationResult:
    program_name: str
    registers: list[int]
    memory: list[int]
    flags: dict[str, int]
    instruction_count: int
    cycles: int
    memory_accesses: int
    cpi: float
    mix: dict[str, int]
    trace: list[TraceStep] = field(default_factory=list)

    def format_trace(self, limit: int | None = None) -> str:
        lines = [
            f"=== Execution Trace: {self.program_name} ===",
            f"{'Step':<5} {'PC':<4} {'IR':<6} {'Action':<24} {'R0-R3':<24} {'Z':<2} {'N':<2} {'Cycles'}",
            "-" * 78,
        ]
        entries = self.trace[:limit] if limit is not None else self.trace
        for t in entries:
            regs_str = " ".join(f"{r}" for r in t.registers[:4])
            lines.append(
                f"{t.step:<5} {t.pc:02X}   {t.ir:04X}   {t.action:<24} {regs_str:<24} "
                f"{t.z_flag:<2} {t.n_flag:<2} {t.total_cycles}"
            )
        if limit is not None and len(self.trace) > limit:
            lines.append(f"... ({len(self.trace) - limit} more steps omitted)")
        lines.append(
            f"Summary: {self.instruction_count} instructions, {self.cycles} cycles, "
            f"CPI = {self.cpi:.2f}, memory accesses = {self.memory_accesses}"
        )
        return "\n".join(lines)


def _update_zn(flags: dict[str, int], value: int) -> None:
    val16 = value & 0xFFFF
    flags["Z"] = 1 if val16 == 0 else 0
    flags["N"] = 1 if (val16 & 0x8000) != 0 else 0


class CPUSimulator:
    """Stateful 16-bit CPU simulator supporting step-by-step and full execution."""

    def __init__(self, spec: ProcessorSpec, mem_cost_m: int | None = None):
        self.spec = spec
        self.m_cost = mem_cost_m if mem_cost_m is not None else spec.config.mem_cost_m
        self.program_name = "Program"
        self.memory = [0] * 256
        self.registers = [0] * 8
        self.flags = {"Z": 0, "N": 0}
        self.pc = 0
        self.ir = 0
        self.cycles = 0
        self.instruction_count = 0
        self.memory_accesses = 0
        self.mix: dict[str, int] = {}
        self.trace: list[TraceStep] = []
        self.halted = False

    def load(self, program: AssembledProgram) -> None:
        self.program_name = program.name
        self.memory = [0] * 256
        for idx, word in enumerate(program.words):
            self.memory[idx] = word & 0xFFFF
        for addr, val in program.data_init.items():
            self.memory[addr] = val & 0xFFFF

        self.registers = [0] * 8
        self.flags = {"Z": 0, "N": 0}
        self.pc = 0
        self.ir = 0
        self.cycles = 0
        self.instruction_count = 0
        self.memory_accesses = 0
        self.mix = {}
        self.trace = []
        self.halted = False

    def step(self) -> TraceStep | None:
        if self.halted:
            return None

        fetched_pc = self.pc
        ir = self.memory[self.pc]
        self.ir = ir
        self.pc = (self.pc + 1) & 0xFF

        opcode = (ir >> 12) & 0xF
        if opcode not in self.spec.names:
            raise RuntimeError(f"Illegal opcode 0x{opcode:X} at PC={fetched_pc:02X}")

        op = self.spec.names[opcode]
        rd = (ir >> 8) & 0xF
        rs = (ir >> 4) & 0xF
        imm = ir & 0xFF

        jump_taken = False
        action = op

        if op == "HLT":
            action = "Stop"
            self.halted = True
        elif op == "LDI":
            self.registers[rd] = imm
            action = f"R{rd} = {imm}"
        elif op == "LD":
            self.registers[rd] = self.memory[imm]
            self.memory_accesses += 1
            action = f"R{rd} = mem[{imm}] ({self.registers[rd]})"
        elif op == "ST":
            self.memory[imm] = self.registers[rd] & 0xFFFF
            self.memory_accesses += 1
            action = f"mem[{imm}] = R{rd} ({self.registers[rd]})"
        elif op == "LDX":
            addr = self.registers[rs] & 0xFF
            self.registers[rd] = self.memory[addr]
            self.memory_accesses += 1
            action = f"R{rd} = mem[R{rs}={addr}] ({self.registers[rd]})"
        elif op == "STX":
            addr = self.registers[rs] & 0xFF
            self.memory[addr] = self.registers[rd] & 0xFFFF
            self.memory_accesses += 1
            action = f"mem[R{rs}={addr}] = R{rd} ({self.registers[rd]})"
        elif op == "MOV":
            self.registers[rd] = self.registers[rs]
            action = f"R{rd} = R{rs} ({self.registers[rd]})"
        elif op == "ADD":
            res = (self.registers[rd] + self.registers[rs]) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} + R{rs} ({res})"
        elif op == "SUB":
            res = (self.registers[rd] - self.registers[rs]) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} - R{rs} ({res})"
        elif op == "CMP":
            res = (self.registers[rd] - self.registers[rs]) & 0xFFFF
            _update_zn(self.flags, res)
            action = f"CMP R{rd}, R{rs} (Z={self.flags['Z']},N={self.flags['N']})"
        elif op == "JMP":
            self.pc = imm
            jump_taken = True
            action = f"PC = {imm:02X}"
        elif op == "JZ":
            if self.flags["Z"] == 1:
                self.pc = imm
                jump_taken = True
                action = f"JZ -> {imm:02X}"
            else:
                action = "JZ (not taken)"
        elif op == "JNZ":
            if self.flags["Z"] == 0:
                self.pc = imm
                jump_taken = True
                action = f"JNZ -> {imm:02X}"
            else:
                action = "JNZ (not taken)"
        elif op == "JN":
            if self.flags["N"] == 1:
                self.pc = imm
                jump_taken = True
                action = f"JN -> {imm:02X}"
            else:
                action = "JN (not taken)"
        elif op == "MUL":
            res = (self.registers[rd] * self.registers[rs]) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} * R{rs} ({res})"
        elif op == "SHL":
            res = (self.registers[rd] << imm) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} << {imm} ({res})"
        elif op == "AND":
            res = (self.registers[rd] & self.registers[rs]) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} & R{rs} ({res})"
        elif op == "XOR":
            res = (self.registers[rd] ^ self.registers[rs]) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} ^ R{rs} ({res})"
        elif op == "ADDI":
            res = (self.registers[rd] + imm) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} + {imm} ({res})"
        elif op == "SWAP":
            self.registers[rd], self.registers[rs] = self.registers[rs], self.registers[rd]
            action = f"SWAP R{rd}, R{rs}"
        elif op == "NOT":
            res = (~self.registers[rd]) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = ~R{rd} ({res})"
        elif op == "INC":
            res = (self.registers[rd] + 1) & 0xFFFF
            self.registers[rd] = res
            _update_zn(self.flags, res)
            action = f"R{rd} = R{rd} + 1 ({res})"
        else:
            raise RuntimeError(f"Unimplemented instruction '{op}'")

        if op in ("LD", "ST", "LDX", "STX"):
            step_cost = self.m_cost
        elif op in ("JMP", "JZ", "JNZ", "JN"):
            step_cost = 2 if jump_taken else 1
        elif op == "MUL":
            step_cost = 3
        else:
            step_cost = 1

        self.cycles += step_cost
        self.instruction_count += 1
        self.mix[op] = self.mix.get(op, 0) + 1

        entry = TraceStep(
            step=self.instruction_count,
            pc=fetched_pc,
            ir=ir,
            op=op,
            action=action,
            registers=list(self.registers),
            z_flag=self.flags["Z"],
            n_flag=self.flags["N"],
            total_cycles=self.cycles,
        )
        self.trace.append(entry)
        return entry

    def run(self, max_steps: int = 50000) -> SimulationResult:
        while not self.halted:
            if self.instruction_count >= max_steps:
                raise RuntimeError(
                    f"Program '{self.program_name}' exceeded {max_steps} steps (possible infinite loop)."
                )
            self.step()
        return self.to_result()

    def to_result(self) -> SimulationResult:
        cpi = self.cycles / self.instruction_count if self.instruction_count > 0 else 0.0
        return SimulationResult(
            program_name=self.program_name,
            registers=list(self.registers),
            memory=list(self.memory),
            flags=dict(self.flags),
            instruction_count=self.instruction_count,
            cycles=self.cycles,
            memory_accesses=self.memory_accesses,
            cpi=cpi,
            mix=dict(self.mix),
            trace=list(self.trace),
        )


def simulate(
    program: AssembledProgram,
    spec: ProcessorSpec,
    mem_cost_m: int | None = None,
    max_steps: int = 50000,
) -> SimulationResult:
    sim = CPUSimulator(spec, mem_cost_m=mem_cost_m)
    sim.load(program)
    return sim.run(max_steps=max_steps)
