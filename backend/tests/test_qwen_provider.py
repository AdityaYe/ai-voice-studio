import os
import sys
import pytest
from unittest.mock import MagicMock, patch
from typing import Any, cast

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.tts_provider import MultiModelProvider, VibeVoiceProvider, Qwen3TTSProvider

def test_multi_model_orchestration():
    provider = MultiModelProvider()
    mock_vibe = MagicMock()
    mock_qwen = MagicMock()
    mock_vibe.synthesize.return_value = b""
    mock_qwen.synthesize.return_value = b""

    provider._vibe_pool["cpu"] = cast(Any, mock_vibe)
    provider._qwen_pool["cpu"] = cast(Any, mock_qwen)

    with patch('core.tts_provider.get_default_device', return_value="cpu"):
        provider.synthesize("test", "VibeVoice-1.5B")
        mock_vibe.synthesize.assert_called_with("test", "VibeVoice-1.5B", None, None, None, None)

        provider.synthesize("test", "Qwen3-TTS-1.7B")
        mock_qwen.synthesize.assert_called_with("test", "Qwen3-TTS-1.7B", None, None, None, None, skip_cleanup=False)

def test_qwen_dependency_check_fail():
    provider = Qwen3TTSProvider()

    with patch('builtins.__import__', side_effect=ImportError("transformers not found")):
        with pytest.raises(ImportError) as excinfo:
            provider._load_model("Qwen3-Model")
        assert "dependencies" in str(excinfo.value).lower()

def test_qwen_voice_design_logs():
    provider = Qwen3TTSProvider()
    provider._load_model = cast(Any, MagicMock()) # Mock actual model loading
    mock_model = MagicMock()
    provider.model = cast(Any, mock_model)
    import torch
    mock_model.generate_custom_voice.return_value = ([torch.zeros(1)], 16000)
    mock_model.generate_voice_design.return_value = ([torch.zeros(1)], 16000)
    mock_model.generate_voice_clone.return_value = ([torch.zeros(1)], 16000)
    provider.processor = cast(Any, MagicMock())
    
    provider._get_silent_wav = MagicMock(return_value=b"mock_audio")
    
    with patch('torch.no_grad'), patch('torchaudio.save'):
        provider.synthesize("test", "Qwen3-TTS-1.7B-CustomVoice")
        provider.synthesize("test", "Qwen3-TTS-1.7B-VoiceDesign", voice_description="deep voice")
        with patch('os.path.exists', return_value=True), patch('builtins.open'):
            provider.synthesize("test", "Qwen3-TTS-1.7B-Base", voice_id="en-test")

    assert cast(Any, provider._load_model).called