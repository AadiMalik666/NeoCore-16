"""
Two-pass assembler for the 16-bit custom processor.
Pass 1: Strip comments, record labels with addresses, collect DATA directives.
Pass 2: Encode each instruction into a 16-bit word (4 hex digits) and build listing.
"""

from dataclasses import dataclass
from processor import ProcessorSpec


@dataclass
class AssembledProgram:
    name: str
    words: list[int]
    data_init: dict[int, int]
    labels: dict[str, int]
    listing: list[tuple[int, int, str]]  # (address, machine_word, source_line)

    def format_listing(self) -> str:
        lines = [
            f"=== Assembly Listing: {self.name} ===",
            f"{'Addr':<6} {'Hex':<6} {'Source'}",
            "-" * 52,
        ]
        for addr, word, src in self.listing:
            lines.append(f"{addr:02X} ({addr:03d})  {word:04X}   {src}")
        if self.data_init:
            data_str = ", ".join(f"[{k}]={v}" for k, v in sorted(self.data_init.items()))
            lines.append(f"DATA init: {data_str}")
        return "\n".join(lines)


def _strip_comment(line: str) -> str:
    for marker in (";", "#"):
        if marker in line:
            line = line.split(marker, 1)[0]
    return line.strip()


def _parse_int(token: str) -> int:
    token = token.strip()
    return int(token, 0) & 0xFFFF


def _parse_reg(token: str) -> int:
    t = token.strip().upper()
    if not t.startswith("R") or not t[1:].isdigit():
        raise ValueError(f"Invalid register '{token}'. Expected R0..R7.")
    reg = int(t[1:])
    if not (0 <= reg <= 7):
        raise ValueError(f"Register out of range '{token}'. Expected R0..R7.")
    return reg


def _parse_addr_or_val(token: str, labels: dict[str, int]) -> int:
    t = token.strip()
    if t in labels:
        return labels[t] & 0xFF
    val = int(t, 0)
    if not (-128 <= val <= 255):
        raise ValueError(f"8-bit value/address out of range: {token}")
    return val & 0xFF


def assemble(source: str, spec: ProcessorSpec, name: str = "Program") -> AssembledProgram:
    labels: dict[str, int] = {}
    data_init: dict[int, int] = {}
    instructions: list[tuple[int, str, str]] = []  # (addr, clean_inst, original_line)

    # --- Pass 1: strip comments, collect DATA, record labels ---
    pc = 0
    for raw_line in source.splitlines():
        clean = _strip_comment(raw_line)
        if not clean:
            continue

        # Handle DATA directive: DATA 128: 10, 20, 30
        if clean.upper().startswith("DATA "):
            rest = clean[5:].strip()
            if ":" not in rest:
                raise ValueError(f"Malformed DATA directive: {raw_line}")
            addr_part, vals_part = rest.split(":", 1)
            base_addr = int(addr_part.strip(), 0)
            for offset, val_tok in enumerate(vals_part.split(",")):
                val_tok = val_tok.strip()
                if val_tok:
                    addr = base_addr + offset
                    if not (0 <= addr < 256):
                        raise ValueError(f"DATA address {addr} out of memory range 0..255")
                    data_init[addr] = _parse_int(val_tok)
            continue

        # Handle label prefix: LOOP: ...
        while ":" in clean:
            label_part, remainder = clean.split(":", 1)
            label = label_part.strip()
            if not label:
                raise ValueError(f"Empty label in line: {raw_line}")
            if label in labels:
                raise ValueError(f"Duplicate label '{label}'")
            labels[label] = pc
            clean = remainder.strip()
            if not clean:
                break

        if clean:
            instructions.append((pc, clean, raw_line.strip()))
            pc += 1

    # --- Pass 2: encode each instruction into 16-bit machine word ---
    words: list[int] = []
    listing: list[tuple[int, int, str]] = []

    for addr, inst_str, orig_line in instructions:
        parts = inst_str.replace(",", " ").split()
        mnemonic = parts[0].upper()
        args = parts[1:]

        if mnemonic not in spec.opcodes:
            raise ValueError(f"Unknown instruction '{mnemonic}' at address {addr}: {orig_line}")

        opcode = spec.opcodes[mnemonic]
        fmt = spec.formats[mnemonic]

        if fmt == "none":
            if args:
                raise ValueError(f"{mnemonic} takes no operands: {orig_line}")
            word = opcode << 12
        elif fmt == "register":
            if len(args) != 2:
                raise ValueError(f"{mnemonic} expects 2 registers (rd, rs): {orig_line}")
            rd = _parse_reg(args[0])
            rs = _parse_reg(args[1])
            word = (opcode << 12) | (rd << 8) | (rs << 4)
        elif fmt == "register_single":
            if len(args) != 1:
                raise ValueError(f"{mnemonic} expects 1 register (rd): {orig_line}")
            rd = _parse_reg(args[0])
            word = (opcode << 12) | (rd << 8)
        elif fmt == "immediate":
            if len(args) != 2:
                raise ValueError(f"{mnemonic} expects rd, value/address: {orig_line}")
            rd = _parse_reg(args[0])
            imm = _parse_addr_or_val(args[1], labels)
            word = (opcode << 12) | (rd << 8) | imm
        elif fmt == "jump":
            if len(args) != 1:
                raise ValueError(f"{mnemonic} expects 1 target address/label: {orig_line}")
            target = _parse_addr_or_val(args[0], labels)
            word = (opcode << 12) | target
        else:
            raise ValueError(f"Unsupported format '{fmt}' for {mnemonic}")

        words.append(word & 0xFFFF)
        listing.append((addr, word & 0xFFFF, orig_line))

    return AssembledProgram(
        name=name,
        words=words,
        data_init=data_init,
        labels=labels,
        listing=listing,
    )
