"""Repository hygiene: trained pickles must never be committed (they can run code on load)."""
import shutil
import subprocess
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which("git") and (BASE / ".git").exists(), "requires a git checkout")
class SinPicklesVersionadosTest(unittest.TestCase):
    def test_no_pickle_or_h5_model_is_tracked(self):
        tracked = subprocess.run(["git", "ls-files", "models"], cwd=BASE, capture_output=True,
                                 text=True, check=True).stdout.split()
        self.assertEqual([f for f in tracked if f.endswith((".pkl", ".h5", ".joblib"))], [])

    def test_gitignore_excludes_pickles(self):
        r = subprocess.run(["git", "check-ignore", "-q", "models/cualquiera.pkl"], cwd=BASE)
        self.assertEqual(r.returncode, 0)
