import unittest

from src.assembler import AssemblerError, assemble_text
from src.assembler import format_intermediate


class AssemblerTests(unittest.TestCase):
    """Tests for parsing, validation and formatting."""

    def test_load_const_spec(self) -> None:
        """Load constant test from specification."""
        commands = assemble_text("load_const 19, 263")
        self.assertEqual(
            commands[0]["fields"], {"A": 5, "B": 19, "C": 263}
        )

    def test_read_mem_spec(self) -> None:
        """Read memory test from specification."""
        commands = assemble_text("read_mem 978, 21")
        self.assertEqual(
            commands[0]["fields"], {"A": 2, "B": 978, "C": 21}
        )

    def test_write_mem_spec(self) -> None:
        """Write memory test from specification."""
        commands = assemble_text("write_mem 516, 9")
        self.assertEqual(
            commands[0]["fields"], {"A": 1, "B": 516, "C": 9}
        )

    def test_rshift_spec(self) -> None:
        """Bitwise right shift test from specification."""
        commands = assemble_text("rshift 20, 10, 897")
        self.assertEqual(
            commands[0]["fields"], {"A": 4, "B": 20, "C": 10, "D": 897}
        )

    def test_format_all_spec_tests(self) -> None:
        """Check formatted output for all spec tests."""
        source = (
            "load_const 19, 263\n"
            "read_mem 978, 21\n"
            "write_mem 516, 9\n"
            "rshift 20, 10, 897\n"
        )
        commands = assemble_text(source)
        expected = (
            "A=5, B=19, C=263\n"
            "A=2, B=978, C=21\n"
            "A=1, B=516, C=9\n"
            "A=4, B=20, C=10, D=897"
        )
        self.assertEqual(format_intermediate(commands), expected)

    def test_unknown_mnemonic(self) -> None:
        """Unknown mnemonic must raise AssemblerError."""
        with self.assertRaises(AssemblerError):
            assemble_text("unknown 1, 2")

    def test_out_of_range(self) -> None:
        """Value exceeding bit field must raise AssemblerError."""
        with self.assertRaises(AssemblerError):
            assemble_text("load_const 32, 10")


if __name__ == "__main__":
    unittest.main()