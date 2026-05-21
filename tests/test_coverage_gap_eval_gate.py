import pytest
from unittest.mock import patch, MagicMock
from cornerstone.runtime.eval_gate import _call_gemini, _call_llm


def test_call_gemini_success():
    mock_genai = MagicMock()
    mock_model = MagicMock()
    mock_genai.GenerativeModel.return_value = mock_model
    mock_model.generate_content.return_value.text = '{"score": 0.9}'

    # Parent "google" mock's .generativeai attribute must point to the same object
    # as sys.modules["google.generativeai"] — Python 3.14 resolves via attribute, not key.
    mock_google = MagicMock()
    mock_google.generativeai = mock_genai
    with patch.dict(
        "sys.modules", {"google": mock_google, "google.generativeai": mock_genai}
    ):
        with patch.dict("os.environ", {"GOOGLE_API_KEY": "fake-key"}):
            res = _call_gemini("system", "prompt", "model")
            assert res == {"score": 0.9}
            mock_genai.configure.assert_called_with(api_key="fake-key")


def test_call_gemini_no_key():
    mock_google = MagicMock()
    with patch.dict(
        "sys.modules", {"google": mock_google, "google.generativeai": mock_google}
    ):
        with patch.dict("os.environ", {"GOOGLE_API_KEY": ""}):
            with pytest.raises(RuntimeError, match="GOOGLE_API_KEY"):
                _call_gemini("system", "prompt", "model")


@patch(
    "cornerstone.runtime.eval_gate.get_llm_config",
    return_value=("gemini", "model", True),
)
@patch("cornerstone.runtime.eval_gate._call_gemini")
@patch("cornerstone.runtime.eval_gate._call_claude")
def test_call_llm_fallback(mock_claude, mock_gemini, mock_config):
    mock_gemini.side_effect = Exception("fail")
    mock_claude.return_value = {"ok": True}

    res = _call_llm("sys", "prompt")
    assert res == {"ok": True}
    assert mock_claude.called


@patch(
    "cornerstone.runtime.eval_gate.get_llm_config",
    return_value=("claude", "model", True),
)
@patch("cornerstone.runtime.eval_gate._call_gemini")
@patch("cornerstone.runtime.eval_gate._call_claude")
def test_call_llm_fallback_claude_to_gemini(mock_claude, mock_gemini, mock_config):
    mock_claude.side_effect = Exception("fail")
    mock_gemini.return_value = {"ok": True}

    res = _call_llm("sys", "prompt")
    assert res == {"ok": True}
    assert mock_gemini.called
