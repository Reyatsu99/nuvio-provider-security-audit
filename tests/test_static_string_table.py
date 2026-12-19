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
        const host=dec(0x11); const partial=dec(0x12);"""
        result = static_string_table.decode_source(source)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["strings"][0]["value"], "https://example.test")
        self.assertFalse(result["rotation_applied"])
        self.assertEqual([x["host"] for x in result["decoded_url_hosts"]], ["example.test"])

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
        source = "function dec(i){i=i-0x20;return arr()[i];} var arr=()=>['a','b']; dec(index());"
        result = static_string_table.decode_source(source)
        self.assertEqual(result["decoded_call_count"], 0)
        self.assertEqual(result["rotation_count"], 0)
        self.assertEqual(result["status"], "table_extracted_no_calls")


    def test_checksum_rotation_and_base64_table_are_resolved(self):
        source = r"""
        function table(){var raw=['mta=','mJa=','mZa=','not-base64'];table=function(){return raw;};return table();}
        function dec(i, unused){i=i-0xcb;var local=table();var value=local[i];if(dec['flag']===undefined){var helper=function(x){return decodeURIComponent(x);};var alphabet='A';alphabet.charAt(0);alphabet.indexOf('A');String.fromCharCode(0);dec['flag']=true;}return value;}
        (function(a,target){var constants={second:0xcc};var alias=dec,items=a();while(!![]){try{var checksum=parseInt(alias(0xcb))/0x1+parseInt(alias(constants.second))/0x1;if(checksum===target)break;else items['push'](items['shift']());}catch(e){items['push'](items['shift']());}}}(table,0x32));
        var alias=dec;const chosen=alias(0xcb);
        """
        result = static_string_table.decode_source(source)
        self.assertTrue(result["rotation_verified"], result)
        self.assertEqual(result["rotation_count"], 1)
        self.assertTrue(result["table_base64_decoded"])
        self.assertEqual(result["strings"][0]["value"], "20")
        self.assertIn("alias", result["decoder_aliases"])

    def test_dynamic_array_is_unsupported(self):
        source = "function dec(i){i=i-1;return arr()[i];} var arr=()=>[makeValue()];"
        self.assertEqual(static_string_table.decode_source(source)["status"], "unsupported")

    def test_arbitrary_python_expression_is_rejected(self):
        self.assertIsNone(static_string_table.safe_number("__import__('os').system('id')"))
        self.assertIsNone(static_string_table.safe_number("x+1"))


if __name__ == "__main__":
    unittest.main()
