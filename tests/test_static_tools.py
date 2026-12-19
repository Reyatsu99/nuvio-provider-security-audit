import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import update_research
import collect_reddit

class StaticToolTests(unittest.TestCase):
    def run_script(self, script, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *map(str, args)],
            check=True, capture_output=True, text=True,
        )

    def test_scanner_distinguishes_eval_marker_from_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.js").write_text(
                'const marker = "eval(function(p,a,c,k,e,d))";\n'
                'eval(userControlledInput);\n'
                'Atomics.wait(view, 0, 0, 100);\n'
                'const uri = decodeURIComponent(value);\n',
                encoding="utf-8",
            )
            result = json.loads(self.run_script("scan_providers.py", root).stdout)
            rules = {item["rule"] for item in result["findings"]}
            self.assertIn("dynamic-eval", rules)
            self.assertIn("blocking-wait", rules)
            self.assertNotIn("function-constructor", rules)
            self.assertNotIn("external-decryption-api", rules)

    def test_external_decryption_api_variable_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.js").write_text(
                "const response = fetch(DECRYPT_API + endpoint);\n",
                encoding="utf-8",
            )
            result = json.loads(self.run_script("scan_providers.py", root).stdout)
            rules = {item["rule"] for item in result["findings"]}
            self.assertIn("external-decryption-api", rules)

    def test_external_decoder_hostname_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.js").write_text(
                'fetch("https://enc-dec.app/api/dec-abyss");\n',
                encoding="utf-8",
            )
            result = json.loads(self.run_script("scan_providers.py", root).stdout)
            rules = {item["rule"] for item in result["findings"]}
            self.assertIn("external-decryption-api", rules)

    def test_domain_extractor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.js").write_text(
                'const endpoint = "https://api.example.test/path";\n',
                encoding="utf-8",
            )
            result = json.loads(self.run_script("extract_domains.py", root).stdout)
            self.assertEqual(result["domain_count"], 1)
            self.assertEqual(result["domains"][0]["host"], "api.example.test")

    def test_domain_extractor_ignores_template_placeholders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.js").write_text(
                'const template = "https://$host/path";\n'
                'const real = "https://real.example.test/path";\n',
                encoding="utf-8",
            )
            result = json.loads(self.run_script("extract_domains.py", root).stdout)
            self.assertEqual([item["host"] for item in result["domains"]], ["real.example.test"])

    def test_manifest_validator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "providers").mkdir()
            (root / "providers" / "a.js").write_text("// fixture\n", encoding="utf-8")
            manifest = {"name": "fixture", "scrapers": [{
                "id": "a", "filename": "providers/a.js", "enabled": True,
                "contentLanguage": ["EN"]
            }]}
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = json.loads(self.run_script("validate_manifest.py", root).stdout)
            rules = {item["rule"] for item in result["issues"]}
            self.assertIn("missing-formats", rules)
            self.assertIn("non-lowercase-language-tag", rules)

    def test_reddit_json_parser_omits_author_identity(self):
        payload = json.dumps({"data": {"children": [{"data": {
            "title": "A Nuvio post", "permalink": "/r/Nuvio/comments/x/a",
            "created_utc": 1, "selftext": "hello", "author": "do-not-store"
        }}]}}).encode()
        entries = collect_reddit.parse_json(payload, "Nuvio")
        self.assertEqual(len(entries), 1)
        self.assertNotIn("author", entries[0])
        self.assertEqual(entries[0]["evidence_class"], "community_report_unverified")

    def test_bing_reddit_rss_parser_filters_subreddit(self):
        xml = b'<?xml version="1.0"?><rss><channel><item><title>Provider issue</title><link>https://www.reddit.com/r/nuvioaddons/comments/x/test/</link><pubDate>Wed, 19 Dec 2026 12:00:00 GMT</pubDate><description>A public report</description></item><item><title>Other</title><link>https://www.reddit.com/r/other/comments/x/test/</link></item></channel></rss>'
        entries = collect_reddit.parse_bing_rss(xml, "nuvioaddons")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["retrieval_method"], "search_indexed_reddit")

    def test_change_summary_tracks_provider_and_domain_deltas(self):
        old_inventory = {"upstream_commit": "old", "providers": [{"id": "a", "source": {"git_blob_sha": "oldsha"}}]}
        old_sources = {"repositories": {"upstream": {"latest_commit": "old"}}}
        old_domains = {"domains": [{"host": "old.example"}]}
        inventory = [{"id": "a", "source": {"git_blob_sha": "newsha"}}, {"id": "b", "source": {"git_blob_sha": "bsha"}}]
        repos = {"upstream": {"repository": "owner/repo", "latest_commit": "new"}}
        changes = update_research.build_change_summary(old_inventory, old_sources, old_domains, inventory, repos, {"new.example": {"b"}}, "new")
        self.assertEqual(changes["providers"]["added"], ["b"])
        self.assertEqual(changes["providers"]["modified"], ["a"])
        self.assertEqual(changes["hostnames_added"], ["new.example"])
        self.assertEqual(changes["hostnames_removed"], ["old.example"])

    def test_updater_domain_parser_ignores_template_placeholders(self):
        self.assertEqual(update_research.safe_host("https://api.example.test/path"), "api.example.test")
        self.assertIsNone(update_research.safe_host("https://$host/path"))
        self.assertIsNone(update_research.safe_host("https://api.$zone/path"))

if __name__ == "__main__":
    unittest.main()
