import os
import pytest
from fastapi.testclient import TestClient
from main import app
from core.config import VOICES_DIR
import io

client = TestClient(app)

@pytest.fixture
def temp_voice_id():
    return "it-test_voice"

def test_upload_voice_with_transcription(temp_voice_id):
    dummy_wav = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80\x3e\x00\x00\x00\x7d\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00"
    
    files = {
        "voice_file": ("test.wav", io.BytesIO(dummy_wav), "audio/wav")
    }
    data = {
        "voice_id": temp_voice_id,
        "transcription": "Questa è una trascrizione di test."
    }
    
    response = client.post("/api/upload-voice", files=files, data=data)
    assert response.status_code == 200
    assert response.json()["voice_id"] == temp_voice_id
    
    assert (VOICES_DIR / f"{temp_voice_id}.wav").exists()
    assert (VOICES_DIR / f"{temp_voice_id}.txt").exists()
    
    with open(VOICES_DIR / f"{temp_voice_id}.txt", "r", encoding="utf-8") as f:
        assert f.read() == "Questa è una trascrizione di test."

def test_update_voice_transcription(temp_voice_id):
    new_text = "Nuova trascrizione aggiornata."
    response = client.post(f"/api/voices/{temp_voice_id}/transcription", json={"transcription": new_text})
    
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    
    with open(VOICES_DIR / f"{temp_voice_id}.txt", "r", encoding="utf-8") as f:
        assert f.read() == new_text

def test_delete_voice(temp_voice_id):
    response = client.delete(f"/api/voices/{temp_voice_id}")
    assert response.status_code == 200
    
    assert not (VOICES_DIR / f"{temp_voice_id}.wav").exists()
    assert not (VOICES_DIR / f"{temp_voice_id}.txt").exists()

def test_cors_headers():
    response = client.options("/api/health", headers={
        "Origin": "http://127.0.0.1:5173",
        "Access-Control-Request-Method": "GET"
    })
    assert response.status_code == 200
    assert "access-control-allow-origin" in response.headers
    assert response.headers["access-control-allow-origin"] in ["*", "http://127.0.0.1:5173"]

def test_language_parameter_in_generation():
    
    data = {
        "text": "Hello world",
        "target_language": "Italian"
    }
    response = client.post("/api/translate-segment", data=data)
    assert response.status_code != 422