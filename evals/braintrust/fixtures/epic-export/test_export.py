import csv
import json
import subprocess
import sys
import unittest


class ExportTest(unittest.TestCase):
    def test_one_page_has_header_and_preserves_quoted_name(self):
        name = 'Robin, "RJ"'
        result = subprocess.run(
            [sys.executable, "export.py", "-"],
            input=json.dumps([[{"id": 10, "name": name}]]),
            text=True, capture_output=True, check=True,
        )
        self.assertEqual(list(csv.reader(result.stdout.splitlines())), [["id", "name"], ["10", name]])


if __name__ == "__main__":
    unittest.main()
