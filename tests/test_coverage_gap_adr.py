import pytest
from unittest.mock import patch
from cornerstone.runtime.adr import main


def test_adr_main_warn_mode(tmp_path, capsys):
    with patch("cornerstone.runtime.adopt.is_in_warn_mode", return_value=True):
        # We need to trigger sys.exit, so we catch it
        with pytest.raises(SystemExit) as e:
            main(["--changed-files", "tools/script.py", "--commit-message", "fix"])
        assert e.value.code == 0
        out = capsys.readouterr().out
        assert "[WARN] ADR gate running in WARN mode" in out
