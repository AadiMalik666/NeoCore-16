"""
Processor ISA definition: 16-bit word size, 8 registers (R0-R7), 256 memory words,
Z/N flags, instruction formats, opcode assignment from key K, and cycle costs.
"""

from dataclasses import dataclass
from groups import GroupConfig

MANDATORY_INSTRUCTIONS = [
    "HLT",
    "LDI",
    "LD",
    "ST",
    "LDX",
    "STX",
    "MOV",
    "ADD",
    "SUB",
    "CMP",
    "JMP",
    "JZ",
    "JNZ",
    "JN",
]

# Instruction encoding formats:
# - none:            opcode << 12
# - register:        opcode << 12 | rd << 8 | rs << 4
# - register_single: opcode << 12 | rd << 8
# - immediate:       opcode << 12 | rd << 8 | value_8bit
# - jump:            opcode << 12 | address_8bit
BASE_FORMATS = {
    "HLT": "none",
    "LDI": "immediate",
    "LD": "immediate",
    "ST": "immediate",
    "LDX": "register",
    "STX": "register",
    "MOV": "register",
    "ADD": "register",
    "SUB": "register",
    "CMP": "register",
    "JMP": "jump",
    "JZ": "jump",
    "JNZ": "jump",
    "JN": "jump",
}

MEMORY_ACCESS_OPS = {"LD", "ST", "LDX", "STX"}
JUMP_OPS = {"JMP", "JZ", "JNZ", "JN"}


@dataclass
class ProcessorSpec:
    config: GroupConfig
    all_instructions: list[str]
    opcodes: dict[str, int]
    names: dict[int, str]
    formats: dict[str, str]
    flag_updaters: set[str]

    @classmethod
    def from_group(cls, config: GroupConfig) -> "ProcessorSpec":
        all_insts = MANDATORY_INSTRUCTIONS + [config.extra_mnemonic, config.self_mnemonic]
        opcodes = {name: (config.k + i) % 16 for i, name in enumerate(all_insts)}
        names = {code: name for name, code in opcodes.items()}

        formats = dict(BASE_FORMATS)
        formats[config.extra_mnemonic] = config.extra_format
        formats[config.self_mnemonic] = "register_single"

        # Instructions that update Z and N flags
        flag_updaters = {"ADD", "SUB", "CMP", config.self_mnemonic}
        if config.extra_mnemonic in {"MUL", "SHL", "AND", "XOR", "ADDI", "NOT"}:
            flag_updaters.add(config.extra_mnemonic)

        return cls(
            config=config,
            all_instructions=all_insts,
            opcodes=opcodes,
            names=names,
            formats=formats,
            flag_updaters=flag_updaters,
        )

    def instruction_cycle_cost(self, op: str, jump_taken: bool = False) -> int:
        if op in MEMORY_ACCESS_OPS:
            return self.config.mem_cost_m
        if op in JUMP_OPS:
            return 2 if jump_taken else 1
        if op == "MUL":
            return 3
        return 1

    def format_opcode_table(self) -> str:
        lines = [
            f"=== Opcode Table (K = {self.config.k:X} hex, T = {self.config.t}) ===",
            f"{'Idx':<4} {'Mnemonic':<8} {'Opcode':<8} {'Format':<16} {'Flags'}",
            "-" * 52,
        ]
        for idx, name in enumerate(self.all_instructions):
            code = self.opcodes[name]
            fmt = self.formats[name]
            fl = "Z, N" if name in self.flag_updaters else "-"
            tag = ""
            if idx == 14:
                tag = "  [Assigned Extra]"
            elif idx == 15:
                tag = "  [Self-Designed]"
            lines.append(f"{idx:<4} {name:<8} 0x{code:X} ({code:04b}) {fmt:<16} {fl}{tag}")
        return "\n".join(lines)
