import unittest

from src.assembler import AssemblerError, assemble_text
from src.assembler import encode_command, encode_program, format_bytes


class AssemblerTests(unittest.TestCase):
    """Tests for parsing, validation and machine encoding."""

    def test_load_const_fields(self) -> None:
        """Load constant fields from specification."""
        cmd = assemble_text("load_const 19, 263")[0]
        self.assertEqual(cmd["fields"], {"A": 5, "B": 19, "C": 263})

    def test_read_mem_bytes(self) -> None:
        """Read memory machine bytes match specification."""
        cmd = assemble_text("read_mem 978, 21")[0]
        expected = "0x92, 0x1E, 0x40, 0x05, 0x00, 0x00"
        self.assertEqual(format_bytes(encode_command(cmd)), expected)

    def test_write_mem_bytes(self) -> None:
        """Write memory machine bytes match specification."""
        cmd = assemble_text("write_mem 516, 9")[0]
        expected = "0x21, 0x10, 0x40, 0x02, 0x00, 0x00"
        self.assertEqual(format_bytes(encode_command(cmd)), expected)

    def test_load_const_bytes(self) -> None:
        """Load constant packed per bit table (A=5, B=19, C=263)."""
        cmd = assemble_text("load_const 19, 263")[0]
        expected = "0x9D, 0x07, 0x01, 0x00, 0x00, 0x00"
        self.assertEqual(format_bytes(encode_command(cmd)), expected)

    def test_rshift_bytes(self) -> None:
        """Right shift packed per bit table (A=4, B=20, C=10, D=897)."""
        cmd = assemble_text("rshift 20, 10, 897")[0]
        expected = "0xA4, 0x2A, 0x70, 0x00, 0x00, 0x00"
        self.assertEqual(format_bytes(encode_command(cmd)), expected)

    def test_program_size(self) -> None:
        """Each command occupies exactly 6 bytes."""
        source = "load_const 19, 263\nread_mem 978, 21\n"
        binary = encode_program(assemble_text(source))
        self.assertEqual(len(binary), 12)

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