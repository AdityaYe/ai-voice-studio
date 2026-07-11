import os
import sys
import pytest
import torch
import numpy as np
from unittest.mock import MagicMock, patch, mock_open
from typing import Any, cast
from pydub import AudioSegment
import io

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.tts_provider import MultiModelProvider, VibeVoiceProvider, Qwen3TTSProvider


def test_multimodel_dispatching():
    provider = MultiModelProvider()
    mock_vibe = MagicMock()
    mock_qwen = MagicMock()
    mock_vibe.synthesize.return_value = b""
    mock_qwen.synthesize.return_value = b""

    provider._vibe_pool["cpu"] = cast(Any, mock_vibe)
    provider._qwen_pool["cpu"] = cast(Any, mock_qwen)

    with patch('core.tts_provider.get_default_device', return_value="cpu"):
        provider.synthesize("Hello", "VibeVoice-1.5B")
        mock_vibe.synthesize.assert_called_once()

        provider.synthesize("Hello", "Qwen3-TTS-1.7B-Base")
        mock_qwen.synthesize.assert_called_once()


@patch('torch.cuda.is_available', return_value=True)
@patch('torch.cuda.device_count', return_value=2)
@patch('torch.cuda.mem_get_info')
def test_gpu_auto_selection(mock_mem, mock_count, mock_avail):
    mock_mem.side_effect = [(2*1024**3, 10*1024**3), (8*1024**3, 10*1024**3)]
    
    provider = Qwen3TTSProvider()
    best_gpu = provider._get_best_gpu()
    
    assert best_gpu == "cuda:1"


def test_qwen3_logic_switching():
    provider = Qwen3TTSProvider()
    mock_model = MagicMock()
    provider.model = cast(Any, mock_model)
    provider._load_model = cast(Any, MagicMock())
    
    mock_wav = [np.zeros(1000)]
    mock_sr = 24000
    mock_model.generate_voice_design.return_value = (mock_wav, mock_sr)
    mock_model.generate_voice_clone.return_value = (mock_wav, mock_sr)
    mock_model.generate_custom_voice.return_value = (mock_wav, mock_sr)

    with patch('torchaudio.save'):
        provider.synthesize("text", "Qwen3-TTS-1.7B-VoiceDesign", voice_description="Deep voice")
        mock_model.generate_voice_design.assert_called_once()

        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open(read_data="test transcription")), \
             patch('torchaudio.load', return_value=(torch.zeros(1, 1000), 16000)):
            
            provider.synthesize("text", "Qwen3-TTS-Base", voice_id="it-marco")
            assert mock_model.generate_voice_clone.called

        provider.synthesize("text", "Qwen3-TTS-CustomVoice")
        mock_model.generate_custom_voice.assert_called_once()


def test_audio_reprocess_logic():
    duration_ms = 1000
    freq = 440
    sample_rate = 22050
    t = np.linspace(0, duration_ms/1000, int(sample_rate * duration_ms/1000), endpoint=False)
    samples = (np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)
    
    audio = AudioSegment(
        samples.tobytes(), 
        frame_rate=sample_rate,
        sample_width=2, 
        channels=1
    )
    
    from scipy.signal import butter, lfilter
    
    raw_samples = np.array(audio.get_array_of_samples()).astype(np.float32)
    
    def butter_bandpass(
        lowcut: float,
        highcut: float,
        fs: int,
        order: int = 5,
        ) -> tuple[Any, Any]:
        nyq = 0.5 * fs
        low = lowcut / nyq
        high = highcut / nyq
        
        result = butter(
            order,
            [low, high],
            btype="band",
            output="ba",
            )
        
        return cast(tuple[Any, Any], result)

    fs = audio.frame_rate
    b, a = butter_bandpass(80,min(8000, fs / 2 - 1),fs,order=5,)
    processed = lfilter(b, a, raw_samples)
    
    max_val = np.max(np.abs(processed))
    assert max_val > 0
    normalized = processed / max_val * 32767.0
    
    assert len(normalized) == len(raw_samples)
    assert np.max(np.abs(normalized)) <= 32767.1