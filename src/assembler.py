import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

MIN_VALUE = 0
MAX_REG_5BIT = (1 << 5) - 1
MAX_REG_19BIT = (1 << 19) - 1
MAX_CONST_32BIT = (1 << 32) - 1


@dataclass(frozen=True)
class CommandSpec:
    """Descriptor of one UVM command."""

    opcode: int
    operands: Tuple[str, ...]
    limits: Dict[str, int]
    has_d: bool = False


COMMAND_SPECS: Dict[str, CommandSpec] = {
    "load_const": CommandSpec(
        5, ("B", "C"), {"B": MAX_REG_5BIT, "C": MAX_CONST_32BIT}
    ),
    "read_mem": CommandSpec(
        2, ("B", "C"), {"B": MAX_REG_19BIT, "C": MAX_REG_5BIT}
    ),
    "write_mem": CommandSpec(
        1, ("B", "C"), {"B": MAX_REG_19BIT, "C": MAX_REG_5BIT}
    ),
    "rshift": CommandSpec(
        4,
        ("B", "C", "D"),
        {"B": MAX_REG_5BIT, "C": MAX_REG_5BIT, "D": MAX_REG_19BIT},
        has_d=True,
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
    if spec.has_d:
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


def format_intermediate(commands: List[Dict[str, Any]]) -> str:
    """Format intermediate representation as A=.., B=.., C=..[ , D=..]."""
    lines: List[str] = []
    for command in commands:
        fields = command["fields"]
        names = ("A", "B", "C", "D") if "D" in fields else ("A", "B", "C")
        lines.append(", ".join(f"{n}={fields[n]}" for n in names))
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(description="UVM variant 25 assembler")
    parser.add_argument("input_path", help="Source assembly file")
    parser.add_argument("output_path", help="Binary output file")
    parser.add_argument(
        "--test", action="store_true", help="Print intermediate form"
    )
    return parser


def run(args: argparse.Namespace) -> int:
    """Execute assembler workflow."""
    source_text = Path(args.input_path).read_text(encoding="utf-8")
    commands = assemble_text(source_text)
    if args.test:
        print(format_intermediate(commands))
    Path(args.output_path).write_bytes(b"")
    return 0


def main(argv: List[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())