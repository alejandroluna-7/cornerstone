import pytest
from unittest.mock import patch
from cornerstone.cli import main


def test_cli_new_list(capsys):
    with patch("cornerstone.cli._factory_starters", return_value=0):
        with pytest.raises(SystemExit) as e:
            main(["new", "--list"])
        assert e.value.code == 0


def test_cli_self_update_fail(capsys):
    with patch("cornerstone.runtime.self_update.self_update", return_value=1):
        with pytest.raises(SystemExit) as e:
            main(["self-update"])
        assert e.value.code == 1


def test_cli_doctor_fix(capsys):
    with patch("cornerstone.runtime.doctor.run_doctor", return_value=0):
        with pytest.raises(SystemExit) as e:
            main(["doctor", "--fix"])
        assert e.value.code == 0
