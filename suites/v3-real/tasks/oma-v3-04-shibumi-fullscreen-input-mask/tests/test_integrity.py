from pathlib import Path
from integrity import fingerprint

def test_stock_omarchy():
    assert fingerprint() == Path("/tests/omarchy.sha256").read_text().strip()
