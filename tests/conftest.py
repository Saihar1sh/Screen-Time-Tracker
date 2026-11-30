import os
import sys
import tempfile
from pathlib import Path

# Must be set before the app module is imported: private data dir + a local stand-in for the GitHub API.
os.environ["STHUD_HOME"] = tempfile.mkdtemp(prefix="sthud_test_")
os.environ["STHUD_UPDATE_API"] = "http://127.0.0.1:18799"
os.environ["STHUD_REPO"] = "test/repo"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
