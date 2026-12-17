import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

MIN_VALUE = 0
MAX_REG_5BIT = (1 << 5) - 1
MAX_REG_19BIT = (1 << 19) - 1
MAX_CONST_32BIT = (1 << 32) - 1
COMMAND_BYTES = 6
OPCODE_BITS = 3
OPCODE_SHIFT = 0
B_SHIFT = 3


@dataclass(frozen=True)
class CommandSpec:
    """Descriptor of one UVM command."""

    opcode: int
    operands: Tuple[str, ...]
    limits: Dict[str, int]
    shifts: Dict[str, int]


COMMAND_SPECS: Dict[str, CommandSpec] = {
    "load_const": CommandSpec(
        opcode=5,
        operands=("B", "C"),
        limits={"B": MAX_REG_5BIT, "C": MAX_CONST_32BIT},
        shifts={"B": 3, "C": 8},
    ),
    "read_mem": CommandSpec(
        opcode=2,
        operands=("B", "C"),
        limits={"B": MAX_REG_19BIT, "C": MAX_REG_5BIT},
        shifts={"B": 3, "C": 22},
    ),
    "write_mem": CommandSpec(
        opcode=1,
        operands=("B", "C"),
        limits={"B": MAX_REG_19BIT, "C": MAX_REG_5BIT},
        shifts={"B": 3, "C": 22},
    ),
    "rshift": CommandSpec(
        opcode=4,
        operands=("B", "C", "D"),
        limits={
            "B": MAX_REG_5BIT,
            "C": MAX_REG_5BIT,
            "D": MAX_REG_19BIT,
        },
        shifts={"B": 3, "C": 8, "D": 13},
    ),
}


class AssemblerError(ValueError):
    """Raised when source program cannot be assembled."""


def parse_line(line: str) -> Tuple[str, List[int]]:
    """Parse one line like 'mnemonic arg1, arg2' into tokens."""
    stripped = line.strip()
    if not stripped or stripped.startswith(";"):
        return "", []
    parts = stripped.replace(",", " ").split()
    mnemonic = parts[0].lower()
    try:
        args = [int(item, 0) for item in parts[1:]]
    except ValueError as exc:
        raise AssemblerError(f"Invalid integer: {stripped}") from exc
    return mnemonic, args


def validate_args(
    mnemonic: str, args: List[int], spec: CommandSpec
) -> Dict[str, int]:
    """Validate argument count and ranges against command spec."""
    if len(args) != len(spec.operands):
        raise AssemblerError(
            f"Command '{mnemonic}' expects {len(spec.operands)} args"
        )
    values: Dict[str, int] = {}
    for name, value in zip(spec.operands, args):
        limit = spec.limits[name]
        if value < MIN_VALUE or value > limit:
            raise AssemblerError(
                f"Operand {name}={value} out of range 0..{limit}"
            )
        values[name] = value
    return values


def build_command(
    mnemonic: str, values: Dict[str, int]
) -> Dict[str, Any]:
    """Create intermediate command object from mnemonic and operands."""
    spec = COMMAND_SPECS[mnemonic]
    fields: Dict[str, Any] = {"A": spec.opcode, "B": values["B"]}
    fields["C"] = values["C"]
    if "D" in values:
        fields["D"] = values["D"]
    return {"mnemonic": mnemonic, "fields": fields}


def assemble_text(source: str) -> List[Dict[str, Any]]:
    """Translate full textual program to intermediate representation."""
    commands: List[Dict[str, Any]] = []
    for line in source.splitlines():
        mnemonic, args = parse_line(line)
        if not mnemonic:
            continue
        if mnemonic not in COMMAND_SPECS:
            raise AssemblerError(f"Unknown mnemonic: {mnemonic}")
        spec = COMMAND_SPECS[mnemonic]
        values = validate_args(mnemonic, args, spec)
        commands.append(build_command(mnemonic, values))
    return commands


def encode_command(command: Dict[str, Any]) -> bytes:
    """Encode one intermediate command into 6 machine bytes."""
    mnemonic = command["mnemonic"]
    fields = command["fields"]
    spec = COMMAND_SPECS[mnemonic]
    value = fields["A"] << OPCODE_SHIFT
    for name in spec.operands:
        value |= fields[name] << spec.shifts[name]
    return value.to_bytes(COMMAND_BYTES, "little")


def encode_program(commands: List[Dict[str, Any]]) -> bytes:
    """Encode list of intermediate commands into binary blob."""
    chunks = [encode_command(cmd) for cmd in commands]
    return b"".join(chunks)


def format_bytes(data: bytes) -> str:
    """Format binary data as comma-separated hex bytes."""
    return ", ".join(f"0x{byte:02X}" for byte in data)


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(description="UVM variant 25 assembler")
    parser.add_argument("input_path", help="Source assembly file")
    parser.add_argument("output_path", help="Binary output file")
    parser.add_argument(
        "--test", action="store_true", help="Print machine bytes"
    )
    return parser


def run(args: argparse.Namespace) -> int:
    """Execute assembler workflow."""
    source_text = Path(args.input_path).read_text(encoding="utf-8")
    commands = assemble_text(source_text)
    binary = encode_program(commands)
    Path(args.output_path).write_bytes(binary)
    if args.test:
        for command in commands:
            print(format_bytes(encode_command(command)))
    print(f"Размер двоичного файла: {len(binary)} байт")
    return 0


def main(argv: List[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())