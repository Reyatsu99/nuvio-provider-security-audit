import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import static_string_table


class StaticStringTableTests(unittest.TestCase):
    def test_direct_table_and_numeric_decoder(self):
        source = String.raw`function dec(i){i=i-0x10;return arr()[i];}
        var arr=function(){return ["alpha","https:\\x2f\\x2fexample.test","omega"];};
        const host=dec(0x11);`
        result = static_string_table.decode_source(source)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["strings"][0]["value"], "https://example.test")
        self.assertFalse(result["rotation_applied"])

    def test_computed_calls_and_rotation_are_not_evaluated(self):
        source = "function dec(i){i=i-0x20;return arr()[i];} var arr=function(){return ['a','b'];}; dec(0x20+1);"
        result = static_string_table.decode_source(source)
        self.assertEqual(result["decoded_call_count"], 0)
        self.assertEqual(result["status"], "table_extracted_no_calls")

    def test_dynamic_array_is_unsupported(self):
        source = "function dec(i){i=i-1;return arr()[i];} var arr=()=>[makeValue()];"
        self.assertEqual(static_string_table.decode_source(source)["status"], "unsupported")


if __name__ == "__main__":
    unittest.main()
