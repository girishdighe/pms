import tempfile, shutil
from pathlib import Path


def make_temp_store():
    """Create a throwaway store dir with the standard layout. Returns Path."""
    d = Path(tempfile.mkdtemp(prefix="pmstore_"))
    for sub in ("todos", "decisions", "events", "notes", "views"):
        (d / sub).mkdir()
    (d / ".pmroot").write_text("")
    (d / "counter.txt").write_text("0")
    return d


def cleanup(path):
    shutil.rmtree(path, ignore_errors=True)
