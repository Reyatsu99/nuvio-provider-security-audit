import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import static_string_table


class StaticStringTableTests(unittest.TestCase):
    def test_direct_table_and_numeric_decoder(self):
        source = r"""function dec(i){i=i-0x10;return arr()[i];}
        var arr=function(){return ["alpha","https:\x2f\x2fexample.test","omega"];};
        const host=dec(0x11);"""
        result = static_string_table.decode_source(source)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["strings"][0]["value"], "https://example.test")
        self.assertFalse(result["rotation_applied"])
        self.assertEqual(result["decoded_url_hosts"][0]["host"], "example.test")

    def test_safe_numeric_arithmetic_is_resolved(self):
        source = "function dec(i){i=i-0x20;return arr()[i];} var arr=()=>['a','b','c']; dec(0x20+1*1);"
        result = static_string_table.decode_source(source)
        self.assertEqual(result["decoded_call_count"], 1)
        self.assertEqual(result["strings"][0]["value"], "b")

    def test_literal_bounded_rotation_is_resolved(self):
        source = """function dec(i){i=i-0x10;return arr()[i];}
        var arr=function(){return ['a','b','c'];};
        for(var n=0;n<2;n++){arr().push(arr().shift());}
        const value=dec(0x10);"""
        result = static_string_table.decode_source(source)
        self.assertEqual(result["rotation_count"], 2)
        self.assertTrue(result["rotation_applied"])
        self.assertEqual(result["strings"][0]["value"], "c")

    def test_computed_rotation_and_dynamic_values_are_not_evaluated(self):
        source = "function dec(i){i=i-0x20;return arr()[i];} var arr=()=>[makeValue(),'b']; dec(index());"
        result = static_string_table.decode_source(source)
        self.assertEqual(result["decoded_call_count"], 0)
        self.assertEqual(result["rotation_count"], 0)
        self.assertEqual(result["status"], "table_extracted_no_calls")

    def test_dynamic_array_is_unsupported(self):
        source = "function dec(i){i=i-1;return arr()[i];} var arr=()=>[makeValue()];"
        self.assertEqual(static_string_table.decode_source(source)["status"], "unsupported")

    def test_arbitrary_python_expression_is_rejected(self):
        self.assertIsNone(static_string_table.safe_number("__import__('os').system('id')"))
        self.assertIsNone(static_string_table.safe_number("x+1"))


if __name__ == "__main__":
    unittest.main()
