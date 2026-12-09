import subprocess
import sys
import unittest

from greeting import render_greeting
from signature import render_signature


class GreetingTest(unittest.TestCase):
    def test_languages_and_fallback(self):
        self.assertEqual(render_greeting(" Ada ", "ES-mx"), "Hola, Ada!")
        self.assertEqual(render_greeting("Ada", "fr"), "Bonjour, Ada!")
        self.assertEqual(render_greeting("Ada", "unknown"), "Hello, Ada!")
        self.assertEqual(render_greeting("", "en"), "Hello, friend!")

    def test_signature_normalization(self):
        self.assertEqual(render_signature(""), "Regards, Orbit.")
        self.assertEqual(render_signature(" Team   Nova "), "Regards, Team Nova.")

    def test_cli_as_a_user(self):
        run = subprocess.run(
            [sys.executable, "-B", "app.py", "Ada", "--locale", "es"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(run.stdout, "Hola, Ada!\nRegards, Orbit.\n")


if __name__ == "__main__":
    unittest.main()
