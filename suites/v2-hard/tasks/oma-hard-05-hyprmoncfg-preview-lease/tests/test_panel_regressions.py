import sys
sys.path.insert(0,"/home/omarchy/market-plugin")
"""Retained panel protocol regressions; runnable from the installation."""
import pytest
from panel_client import Panel

def test_protocol_version(tmp_path):
    with Panel(tmp_path) as panel:
        assert panel.request("ping") == {"protocol": 1}

def test_error_does_not_close_panel(tmp_path):
    with Panel(tmp_path) as panel:
        with pytest.raises(ValueError):
            panel.request("operation-that-does-not-exist")
        assert panel.request("ping")["protocol"] == 1

def test_initial_session_and_bad_duration(tmp_path):
    with Panel(tmp_path) as panel:
        assert panel.request("status", client="sidebar") == {
            "profile":"native", "pending":False, "token":None
        }
        with pytest.raises(ValueError):
            panel.request("preview", client="sidebar", profile="presentation", ttl_ms=2)
        assert not panel.request("cancel", client="sidebar", token="obsolete")
