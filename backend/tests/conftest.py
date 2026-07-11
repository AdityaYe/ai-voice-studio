import io
import sys
import os
import pytest
from pydub import AudioSegment

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def make_silent_wav(duration_ms: int = 500) -> bytes:
    buf = io.BytesIO()
    AudioSegment.silent(duration=duration_ms).export(buf, format="wav")
    return buf.getvalue()


@pytest.fixture
def silent_wav():
    return make_silent_wav


@pytest.fixture
def app_client():
    from unittest.mock import MagicMock, patch
    from fastapi.testclient import TestClient

    mock_engine = MagicMock()
    mock_engine.synthesize.return_value = make_silent_wav(500)
    mock_engine.synthesize_batch.return_value = [make_silent_wav(500)]

    with patch("core.tts_provider.tts_engine", mock_engine):
        from main import app
        yield TestClient(app)