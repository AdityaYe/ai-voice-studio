import os
import io
import torch
import gc
import numpy as np
import functools
from typing import Any, Optional, Protocol, TypeAlias, cast
from core.tts.base import TTSProvider

AudioArray: TypeAlias = np.ndarray[Any, Any]
QwenGenerateResult: TypeAlias = tuple[list[AudioArray], int]


class _QwenInnerModel(Protocol):
    config: Any

    def to(self, device: str) -> Any: ...


class _QwenTTSModel(Protocol):
    model: _QwenInnerModel

    @classmethod
    def from_pretrained(cls, pretrained_model_name_or_path: str, **kwargs: Any) -> "_QwenTTSModel": ...

    def generate_voice_clone(
        self,
        text: str | list[str],
        language: str | list[str] | None = None,
        ref_audio: str | list[str] | None = None,
        ref_text: str | list[str | None] | None = None,
        x_vector_only_mode: bool | list[bool] = False,
        **kwargs: Any,
    ) -> QwenGenerateResult: ...

    def generate_voice_design(
        self,
        text: str | list[str],
        instruct: str | list[str],
        language: str | list[str] | None = None,
        **kwargs: Any,
    ) -> QwenGenerateResult: ...

    def generate_custom_voice(
        self,
        text: str | list[str],
        speaker: str | list[str],
        language: str | list[str] | None = None,
        instruct: str | list[str] | None = None,
        **kwargs: Any,
    ) -> QwenGenerateResult: ...

class Qwen3TTSProvider(TTSProvider):
    def __init__(self, device: str | None = None):
        self.base_model_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "model"))
        self.voices_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "voices"))

        self.loaded_model_name: str | None = None
        self.model: _QwenTTSModel | None = None
        self.processor: Any | None = None
        self.actual_device: str | None = None

        if device:
            self.device = device
            self.dtype = torch.bfloat16 if device.startswith("cuda") else torch.float32
        elif torch.cuda.is_available():
            self.device = "cuda:0"
            self.dtype = torch.bfloat16
        elif torch.backends.mps.is_available():
            self.device = "mps"
            self.dtype = torch.float32
        else:
            self.device = "cpu"
            self.dtype = torch.float32

        print(f"[Qwen-TTS] Device: {self.device}, dtype: {self.dtype}")

    def _load_model(self, model_name: str):
        if self.loaded_model_name == model_name and self.model is not None:
            return
        
        if self.model is not None:
            print(f"[Qwen-TTS] Unloading previous model {self.loaded_model_name} to free VRAM")
            try:
                if hasattr(self.model, "to"):
                    self.model.model.to("cpu")
            except:
                pass
            self.model = None
            self.processor = None
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        
        try:
            import transformers
            import accelerate
        except ImportError:
            raise ImportError(
                "Required dependencies (transformers, accelerate) not found. "
                "Please run the installer again."
            )

        model_dir = os.path.join(self.base_model_dir, model_name)
        if not os.path.exists(model_dir):
            raise FileNotFoundError(f"Qwen3-TTS weights not found at: {model_dir}")

        print(f"[Qwen-TTS] Loading model '{model_name}' from {model_dir}...")
        try:
            from qwen_tts import Qwen3TTSModel
            qwen_model_cls = cast(type[_QwenTTSModel], Qwen3TTSModel)
            target_device = self.device
            is_cuda = self.device.startswith("cuda")

            try:
                self.model = qwen_model_cls.from_pretrained(
                    model_dir,
                    dtype=self.dtype,
                    device_map={"": target_device} if is_cuda else None,
                    attn_implementation="flash_attention_2" if is_cuda else "sdpa"
                )
            except Exception as e:
                print(f"[Qwen-TTS] Flash Attention 2 failed or not supported, falling back to sdpa: {e}")
                self.model = qwen_model_cls.from_pretrained(
                    model_dir,
                    dtype=self.dtype,
                    device_map={"": target_device} if is_cuda else None,
                    attn_implementation="sdpa"
                )

            config = getattr(self.model.model, "config", None)
            if config is not None:
                config.pad_token_id = config.eos_token_id

            self.loaded_model_name = model_name
            self.actual_device = target_device 
        except Exception as e:
            print(f"[Qwen-TTS] Error loading model: {e}")
            raise RuntimeError(f"Error loading Qwen3-TTS weights: {e}")

    @staticmethod
    def _detect_language(text: str, explicit: Optional[str] = None) -> str:
        if explicit:
            return explicit
        return "Italian" if any(c in text.lower() for c in "àèéìòù") else "English"

    def _get_silent_wav(self, duration_ms: int = 500) -> bytes:
        from pydub import AudioSegment
        buf = io.BytesIO()
        AudioSegment.silent(duration=duration_ms).export(buf, format="wav")
        return buf.getvalue()

    def _wav_from_tensor(self, audio_data, sr: int) -> bytes:
        if not torch.is_tensor(audio_data):
            audio_tensor = torch.from_numpy(audio_data).float()
        else:
            if hasattr(audio_data, 'device') and str(audio_data.device) == 'mps':
                torch.mps.synchronize()
            audio_tensor = audio_data.detach().cpu().float()
        if audio_tensor.dim() == 1:
            audio_tensor = audio_tensor.unsqueeze(0)
        arr = audio_tensor.squeeze(0).numpy()
        if arr.size == 0 or (arr.max() == 0.0 and arr.min() == 0.0):
            print(f"[Qwen-TTS] WARNING: silent audio tensor (size={arr.size}, sr={sr})")
        buf = io.BytesIO()
        import soundfile as sf
        sf.write(buf, arr, sr, format="WAV")
        buf.seek(0)
        return buf.getvalue()

    @functools.lru_cache(maxsize=64)
    def _get_voice_ref(self, voice_id: str):
        safe_id = os.path.basename(voice_id)
        voice_file = safe_id if safe_id.endswith(".wav") else safe_id + ".wav"
        voice_path = os.path.join(self.voices_dir, voice_file)
        if not os.path.exists(voice_path):
            raise FileNotFoundError(f"Voice reference '{voice_id}' not found.")
        ref_text = None
        txt_path = voice_path.replace(".wav", ".txt")
        if os.path.exists(txt_path):
            with open(txt_path, "r", encoding="utf-8") as f:
                ref_text = f.read().strip()
            print(f"[Qwen-TTS] Cached transcription for '{voice_id}' ({len(ref_text)} chars)")
        return voice_path, ref_text

    def _load_voice_file(self, voice_id: str) -> str:
        path, _ = self._get_voice_ref(voice_id)
        return path

    def _require_model(self) -> _QwenTTSModel:
        if self.model is None:
            raise RuntimeError("Qwen3-TTS model is not loaded")
        return self.model

    def _vram_cleanup(self, local_vars: dict):
        for name in ("wavs", "audio_data", "audio_tensor"):
            if name in local_vars:
                del local_vars[name]
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def synthesize(self, text: str, model_name: str, reference_audio_path: Optional[str] = None, voice_id: Optional[str] = None, voice_description: Optional[str] = None, language: Optional[str] = None, skip_cleanup: bool = False) -> bytes:
        if not text or not text.strip():
            return self._get_silent_wav()

        self._load_model(model_name)
        model = self._require_model()
        language = self._detect_language(text, language)
        print(f"[Qwen-TTS] synthesize [lang={language}]")

        ref_text = None
        if voice_id:
            try:
                reference_audio_path, ref_text = self._get_voice_ref(voice_id)
            except Exception as e:
                print(f"[Qwen-TTS] Warning: Voice reference not found: {e}")
                reference_audio_path = None

        _locals: dict = {}
        try:
            is_design_model = "VoiceDesign" in model_name
            is_custom_model = "CustomVoice" in model_name
            is_base_model = "Base" in model_name

            if voice_description and (is_design_model or is_base_model):
                print(f"[Qwen-TTS] Mode: Voice Design ({language})")
                _locals["wavs"], sr = model.generate_voice_design(
                    text=text, instruct=voice_description, language=language
                )
            elif reference_audio_path and (is_base_model or is_custom_model or not is_design_model):
                print(f"[Qwen-TTS] Mode: Voice Clone [tx={'yes' if ref_text else 'no'}] ({language})")
                try:
                    _locals["wavs"], sr = model.generate_voice_clone(
                        text=text, ref_audio=reference_audio_path, ref_text=ref_text,
                        language=language, x_vector_only_mode=not bool(ref_text)
                    )
                except Exception as e:
                    if "sox" in str(e).lower():
                        print("[Qwen-TTS] ERROR: SoX is required for Voice Cloning. Install: brew install sox")
                    raise
            elif is_custom_model:
                speaker = "Vivian"
                if voice_id:
                    potential = voice_id.split('-')[-1].capitalize()
                    if potential in ["Vivian", "Ryan", "Daisy", "Bella"]:
                        speaker = potential
                print(f"[Qwen-TTS] Mode: Custom Built-in [Speaker: {speaker}] ({language})")
                _locals["wavs"], sr = model.generate_custom_voice(
                    text=text, language=language, speaker=speaker
                )
            elif is_base_model:
                raise ValueError(
                    f"Model '{model_name}' is a Base model and requires a reference audio (Voice Cloning). "
                    f"Select a voice in the dropdown or install a CustomVoice model."
                )
            else:
                raise ValueError(f"Unsupported configuration for model '{model_name}'.")

            return self._wav_from_tensor(_locals["wavs"][0], sr)

        except Exception as e:
            print(f"[Qwen-TTS] Synthesis error: {e}")
            import traceback; traceback.print_exc()
            raise RuntimeError(f"Qwen3-TTS inference failed: {e}")
        finally:
            if not skip_cleanup:
                self._vram_cleanup(_locals)

    def _call_model_batch(self, model_name: str, texts: list[str], language: str,
                          reference_audio_path: Optional[str], ref_text: Optional[str],
                          voice_id: Optional[str], voice_description: Optional[str]) -> QwenGenerateResult:
        model = self._require_model()
        is_design_model = "VoiceDesign" in model_name
        is_custom_model = "CustomVoice" in model_name
        is_base_model = "Base" in model_name

        if voice_description and (is_design_model or is_base_model):
            return model.generate_voice_design(
                text=texts, instruct=voice_description, language=language
            )
        elif reference_audio_path and (is_base_model or is_custom_model or not is_design_model):
            return model.generate_voice_clone(
                text=texts, ref_audio=reference_audio_path, ref_text=ref_text,
                language=language, x_vector_only_mode=not bool(ref_text)
            )
        elif is_custom_model:
            speaker = "Vivian"
            if voice_id:
                potential = voice_id.split('-')[-1].capitalize()
                if potential in ["Vivian", "Ryan", "Daisy", "Bella"]:
                    speaker = potential
            return model.generate_custom_voice(
                text=texts, language=language, speaker=speaker
            )
        else:
            raise ValueError(
                f"Model '{model_name}' is a Base model and requires a reference audio."
            )

    def synthesize_batch(self, texts: list[str], model_name: str, reference_audio_path: Optional[str] = None, voice_id: Optional[str] = None, voice_description: Optional[str] = None, language: Optional[str] = None) -> list[bytes]:
        if not texts:
            return []

        self._load_model(model_name)

        ref_text = None
        if voice_id:
            try:
                reference_audio_path, ref_text = self._get_voice_ref(voice_id)
            except Exception as e:
                print(f"[Qwen-TTS] Warning: Voice reference not found: {e}")
                reference_audio_path = None

        per_text_lang = [self._detect_language(t, language) for t in texts]

        groups = []
        for i, (t, lang) in enumerate(zip(texts, per_text_lang)):
            if groups and groups[-1][0] == lang:
                groups[-1][1].append((i, t))
            else:
                groups.append((lang, [(i, t)]))

        results = [b""] * len(texts)
        _locals: dict = {}

        try:
            for lang, group_items in groups:
                orig_indices = [idx for idx, _ in group_items]
                group_texts = [t for _, t in group_items]
                print(f"[Qwen-TTS] Batch [{lang}]: {len(group_texts)} segment(s)")

                _locals["wavs"], sr = self._call_model_batch(
                    model_name, group_texts, lang,
                    reference_audio_path, ref_text, voice_id, voice_description
                )

                for pos, wav in enumerate(_locals["wavs"]):
                    results[orig_indices[pos]] = self._wav_from_tensor(wav, sr)
                    del wav

                del _locals["wavs"]

            return results

        except Exception as e:
            print(f"[Qwen-TTS] Batch Synthesis error: {e}")
            import traceback; traceback.print_exc()
            raise RuntimeError(f"Qwen3-TTS batch inference failed: {e}")
        finally:
            self._vram_cleanup(_locals)