from abc import ABC, abstractmethod
from typing import Optional, Union
import torch

class TTSProvider(ABC):

    def _get_best_gpu(self) -> str:
        from core.device_utils import get_default_device
        device = get_default_device()
        if device.startswith("cuda:") and torch.cuda.device_count() > 1:
            try:
                idx = int(device.split(":")[1])
                free, _ = torch.cuda.mem_get_info(idx)
                print(f"[TTS] Selecting best GPU: {device} ({free / 1024**3:.2f} GB free)")
            except Exception:
                pass
        return device

    @abstractmethod
    def synthesize(self, text: str, model_name: str, reference_audio_path: Optional[str] = None, voice_id: Optional[str] = None, voice_description: Optional[str] = None, language: Optional[str] = None) -> bytes:
        pass

    @abstractmethod
    def synthesize_batch(self, texts: list[str], model_name: str, reference_audio_path: Optional[str] = None, voice_id: Optional[str] = None, voice_description: Optional[str] = None, language: Optional[str] = None) -> list[bytes]:
        pass
