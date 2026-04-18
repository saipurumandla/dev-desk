from unittest.mock import MagicMock, patch

import numpy as np

from app.embed import embedder


def _model(prompts):
    m = MagicMock()
    m.prompts = prompts
    m.encode.return_value = np.array([[0.5, 0.5]])
    return m


def test_query_uses_prompt_when_model_has_one():
    m = _model({"query": "Instruct: find code\nQuery:", "document": ""})
    with patch.object(embedder, "get_model", return_value=m):
        assert embedder.embed_query("retry") == [0.5, 0.5]
    assert m.encode.call_args.kwargs["prompt_name"] == "query"


def test_query_plain_for_models_without_prompt():
    m = _model({"query": "", "document": ""})
    with patch.object(embedder, "get_model", return_value=m):
        embedder.embed_query("retry")
    assert "prompt_name" not in m.encode.call_args.kwargs
