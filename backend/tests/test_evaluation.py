import json
from unittest.mock import Mock

import httpx
import pytest
from pydantic import SecretStr

from scripts import evaluate_ai as evaluation


@pytest.fixture
def post(monkeypatch):
    monkeypatch.setattr(evaluation.settings, "ai_provider", "auto")
    monkeypatch.setattr(evaluation.settings, "openai_api_key", SecretStr("test-only"))
    mock = Mock()
    monkeypatch.setattr(httpx, "post", mock)
    return mock


def test_offline_by_default(post, capsys):
    assert len({question for question, _ in evaluation.CASES}) == 30
    assert evaluation.main([]) == 0
    report = capsys.readouterr().out
    assert "Wrong filters: 0." in report
    assert "Case 1:" not in report
    post.assert_not_called()


def test_reject_excessive_limit_and_missing_key(post, monkeypatch):
    with pytest.raises(SystemExit):
        evaluation.main(["--live", "--limit", "31"])
    monkeypatch.setattr(evaluation.settings, "openai_api_key", SecretStr(""))
    with pytest.raises(SystemExit):
        evaluation.main(["--live"])
    post.assert_not_called()


def test_stop_on_outage_without_credit_for_fallback(post, capsys):
    post.side_effect = httpx.ConnectError("private")
    assert evaluation.main(["--live"]) == 1
    report = capsys.readouterr().out
    assert "Stopped at case 1" in report and "private" not in report
    post.assert_called_once()


def test_live_usage_and_score_with_simulated_response(post, capsys):
    text = json.dumps({"outcome": "ok", **evaluation.OFFICIAL})
    post.return_value = httpx.Response(
        200,
        json={
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": text}],
                }
            ],
            "usage": {"input_tokens": 100, "output_tokens": 10},
        },
    )
    assert (
        evaluation.main(
            ["--live", "--limit", "1", "--usd-per-million", "2", "5", "--strict"]
        )
        == 0
    )
    report = capsys.readouterr().out
    assert "Exact: 1/1" in report and "0.000250" in report
    assert "test-only" not in report
    post.assert_called_once()
