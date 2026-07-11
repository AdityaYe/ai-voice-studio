import os
import torch
import io
import gc
import re
import importlib
import importlib.util
from collections.abc import MutableMapping
from typing import Any, Protocol, TypeAlias, cast
from core.tts.base import TTSProvider

TensorMapping: TypeAlias = MutableMapping[str, Any]


class _VibeAudioProcessor(Protocol):
    sampling_rate: int


class _VibeProcessor(Protocol):
    tokenizer: Any
    audio_processor: _VibeAudioProcessor

    @classmethod
    def from_pretrained(cls, pretrained_model_name_or_path: str, **kwargs: Any) -> "_VibeProcessor": ...

    def __call__(self, **kwargs: Any) -> TensorMapping: ...


class _VibeGenerationOutput(Protocol):
    speech_outputs: list[torch.Tensor] | None


class _VibeModel(Protocol):
    @classmethod
    def from_pretrained(cls, pretrained_model_name_or_path: str, **kwargs: Any) -> "_VibeModel": ...

    def to(self, device: str) -> Any: ...
    def eval(self) -> Any: ...
    def set_ddpm_inference_steps(self, num_steps: int) -> Any: ...
    def generate(self, **kwargs: Any) -> _VibeGenerationOutput: ...

class VibeVoiceProvider(TTSProvider):
    def __init__(self, device: str | None = None):
        self.base_model_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "model"))
        self.voices_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "voices"))

        self.loaded_model_name: str | None = None
        self.model: _VibeModel | None = None
        self.processor: _VibeProcessor | None = None

        if device:
            self.device = device
            if device.startswith("cuda"):
                self.dtype = torch.float16
                self.attn_impl = "flash_attention_2" if importlib.util.find_spec("flash_attn") else "sdpa"
            else:
                self.dtype = torch.float32
                self.attn_impl = "sdpa"
        elif torch.cuda.is_available():
            self.device = "cuda:0"
            self.dtype = torch.float16
            self.attn_impl = "flash_attention_2" if importlib.util.find_spec("flash_attn") else "sdpa"
        elif torch.backends.mps.is_available():
            self.device = "mps"
            self.dtype = torch.float32
            self.attn_impl = "sdpa"
        else:
            self.device = "cpu"
            self.dtype = torch.float32
            self.attn_impl = "sdpa"

        print(f"[VibeVoice] Device: {self.device}, dtype: {self.dtype}")

    def _load_model(self, model_name: str):
        if self.loaded_model_name == model_name and self.model is not None:
            return
        
        if self.model is not None:
            print(f"[TTS] Unloading previous model {self.loaded_model_name} to free VRAM")
            self.model.to("cpu")
            self.model = None
            self.processor = None
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        
        import sys
        current_dir = os.path.dirname(os.path.abspath(__file__)) # backend/core/tts
        core_dir = os.path.dirname(current_dir) # backend/core
        backend_dir = os.path.dirname(core_dir) # backend
        vendors_dir = os.path.join(backend_dir, "vendors")
        
        if "vibevoice" in sys.modules:
            del sys.modules["vibevoice"]
            
        for d in [backend_dir, vendors_dir]:
            if os.path.exists(d) and d not in sys.path:
                sys.path.insert(0, d)
                print(f"[TTS] Added to sys.path: {d}")
            
        try:
            vibevoice = importlib.import_module("vibevoice")
            print(f"[TTS] VibeVoice module located at: {getattr(vibevoice, '__file__', '<unknown>')}")
            
            from vendors.vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference
            from vendors.vibevoice.processor.vibevoice_processor import VibeVoiceProcessor
            vibe_model_cls = cast(type[_VibeModel], VibeVoiceForConditionalGenerationInference)
            vibe_processor_cls = cast(type[_VibeProcessor], VibeVoiceProcessor)
        except ImportError as e:
            print(f"[TTS] Vendored import failed: {e}")
            raise ImportError(
                f"Vendored VibeVoice source not found or internal imports failing. Error: {e}"
            )

        model_dir = os.path.join(self.base_model_dir, model_name)
        if not os.path.exists(model_dir):
            raise FileNotFoundError(f"Model directory not found: {model_dir}")
        
        print(f"[TTS] Loading VibeVoice model '{model_name}' from {model_dir}...")
        
        try:
            self.processor = vibe_processor_cls.from_pretrained(model_dir)
            
            target_device = self.device
            
            try:
                if self.device == "mps":
                    self.model = vibe_model_cls.from_pretrained(
                        model_dir,
                        dtype=self.dtype,
                        attn_implementation=self.attn_impl,
                        device_map=None,
                    )
                    self.model.to("mps")
                elif self.device.startswith("cuda"):
                    self.model = vibe_model_cls.from_pretrained(
                        model_dir,
                        torch_dtype=self.dtype,
                        device_map={"": target_device},
                        attn_implementation=self.attn_impl,
                    )
                    self.model.to(target_device)
                else:
                    self.model = vibe_model_cls.from_pretrained(
                        model_dir,
                        torch_dtype=self.dtype,
                        device_map="cpu",
                        attn_implementation=self.attn_impl,
                    )
            except Exception as e:
                if self.attn_impl == "flash_attention_2":
                    print(f"[TTS] Attention implementation {self.attn_impl} failed, falling back to sdpa")
                self.model = vibe_model_cls.from_pretrained(
                    model_dir,
                    torch_dtype=self.dtype,
                    device_map=({"": target_device} if self.device.startswith("cuda") else
                                (self.device if self.device == "cpu" else None)),
                    attn_implementation='sdpa'
                )
                if self.device == "mps":
                    self.model.to("mps")
            
            self.model.eval()
            self.model.set_ddpm_inference_steps(num_steps=20)
            self.loaded_model_name = model_name
            print(f"[TTS] Model '{model_name}' loaded successfully")
            
        except ImportError as e:
            raise ImportError(
                f"VibeVoice library not found. Install it with: pip install vibevoice\nError: {e}"
            )
        except Exception as e:
            raise RuntimeError(f"Error loading VibeVoice model: {e}")

    def _load_voice_file(self, voice_id: str) -> str:
        safe_voice_id = os.path.basename(voice_id)
        
        if not safe_voice_id.endswith(".wav"):
            voice_file = safe_voice_id + ".wav"
        else:
            voice_file = safe_voice_id
        
        voice_path = os.path.join(self.voices_dir, voice_file)
        
        if not os.path.exists(voice_path):
            available_voices = [f[:-4] for f in os.listdir(self.voices_dir) if f.endswith('.wav')] if os.path.exists(self.voices_dir) else []
            raise FileNotFoundError(
                f"Voice '{voice_id}' not found in {self.voices_dir}. "
                f"Available voices: {available_voices}"
            )
        
        print(f"[TTS] Found voice reference: {voice_id}")
        return voice_path

    def _require_loaded(self) -> tuple[_VibeModel, _VibeProcessor]:
        if self.model is None or self.processor is None:
            raise RuntimeError("VibeVoice model is not loaded")
        return self.model, self.processor

    def _move_tensor_inputs(self, inputs: TensorMapping) -> TensorMapping:
        for key, value in inputs.items():
            if torch.is_tensor(value):
                inputs[key] = value.to(self.device)
        return inputs

    @staticmethod
    def _complete_results(results: list[bytes | None]) -> list[bytes]:
        missing = [idx for idx, value in enumerate(results) if value is None]
        if missing:
            raise RuntimeError(f"Missing synthesized audio for segment(s): {missing}")
        return [value for value in results if value is not None]

    def synthesize(self, text: str, model_name: str, reference_audio_path: str | None = None, voice_id: str | None = None, voice_description: str | None = None, language: str | None = None) -> bytes:
        if voice_description:
            print("[TTS] Warning: VibeVoice does not support voice_description (Voice Design). Ignoring.")

        if not text or not text.strip():
            print(f"[TTS] Warning: Empty text provided")
            from pydub import AudioSegment
            silent_audio = AudioSegment.silent(duration=1000)
            buf = io.BytesIO()
            silent_audio.export(buf, format="wav")
            return buf.getvalue()
        
        self._load_model(model_name)
        model, processor = self._require_loaded()
        
        if voice_id:
            reference_audio_path = self._load_voice_file(voice_id)
        
        if not reference_audio_path or not os.path.exists(reference_audio_path):
            raise ValueError(
                f"No valid reference audio provided. Either voice_id or reference_audio_path must be specified and exist."
            )
        
        try:
            clean_text = re.sub(r'^Speaker\s+\d+:\s*', '', text, flags=re.IGNORECASE).strip()
            formatted_text = f"Speaker 0: {clean_text}"
            
            inputs = processor(
                text=[formatted_text],
                voice_samples=[[reference_audio_path]],
                padding=True,
                return_tensors="pt",
                return_attention_mask=True,
            )
            
            inputs = self._move_tensor_inputs(inputs)
            
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=None,
                    cfg_scale=2.0, # Increased for better stability
                    tokenizer=processor.tokenizer,
                    generation_config={'do_sample': True, 'temperature': 0.1},
                    verbose=False,
                    is_prefill=True,
                )
            
            if outputs.speech_outputs and len(outputs.speech_outputs) > 0:
                sample_rate = getattr(processor.audio_processor, "sampling_rate", 24000)
                return self._wav_bytes_from_tensor(outputs.speech_outputs[0], sample_rate)
            else:
                raise RuntimeError("No audio output generated by the model")
                
        except Exception as e:
            print(f"[TTS] Error during synthesis: {e}")
            raise RuntimeError(f"Error generating audio with VibeVoice: {e}")

    def _wav_bytes_from_tensor(self, audio_data, sample_rate: int) -> bytes:
        if torch.is_tensor(audio_data):
            audio_np = audio_data.detach().cpu().float().numpy()
        else:
            audio_np = audio_data
        
        if len(audio_np.shape) > 1:
            audio_np = audio_np.squeeze()
            
        buf = io.BytesIO()
        import soundfile as sf
        sf.write(buf, audio_np, sample_rate, format="WAV")
        buf.seek(0)
        return buf.getvalue()

    def _silent_wav(self, duration_ms: int = 1000) -> bytes:
        from pydub import AudioSegment
        silent = AudioSegment.silent(duration=duration_ms)
        buf = io.BytesIO()
        silent.export(buf, format="wav")
        return buf.getvalue()

    def synthesize_batch(self, texts: list[str], model_name: str, reference_audio_path: str | None = None, voice_id: str | None = None, voice_description: str | None = None, language: str | None = None) -> list[bytes]:
        if not texts:
            return []

        results: list[bytes | None] = [None] * len(texts)
        active_indices = []
        for i, text in enumerate(texts):
            if not text or not text.strip():
                results[i] = self._silent_wav()
            else:
                active_indices.append(i)

        if not active_indices:
            return self._complete_results(results)

        active_texts = [texts[i] for i in active_indices]

        self._load_model(model_name)
        model, processor = self._require_loaded()

        if voice_id and not reference_audio_path:
            reference_audio_path = self._load_voice_file(voice_id)

        if not reference_audio_path or not os.path.exists(reference_audio_path):
            raise ValueError("No valid reference audio provided for VibeVoice batch synthesis.")

        try:
            sample_rate = processor.audio_processor.sampling_rate
        except AttributeError:
            sample_rate = 24000

        try:
            clean_active_texts = [re.sub(r'^Speaker\s+\d+:\s*', '', t, flags=re.IGNORECASE).strip() for t in active_texts]
            formatted_texts = [f"Speaker 0: {t}" for t in clean_active_texts]
            voice_samples = [[reference_audio_path]] * len(active_texts)

            inputs = processor(
                text=formatted_texts,
                voice_samples=voice_samples,
                padding=True,
                return_tensors="pt",
                return_attention_mask=True,
            )
            inputs = self._move_tensor_inputs(inputs)

            print(f"[TTS] VibeVoice batched generate: {len(active_texts)} segments")
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=None,
                    cfg_scale=2.0, # Increased for better stability
                    tokenizer=processor.tokenizer,
                    generation_config={'do_sample': True, 'temperature': 0.1},
                    verbose=False,
                    is_prefill=True,
                )

            if not outputs.speech_outputs or len(outputs.speech_outputs) != len(active_texts):
                raise RuntimeError(
                    f"Expected {len(active_texts)} outputs, got "
                    f"{len(outputs.speech_outputs) if outputs.speech_outputs else 0}"
                )

            for idx, orig_i in enumerate(active_indices):
                results[orig_i] = self._wav_bytes_from_tensor(outputs.speech_outputs[idx], sample_rate)

            print(f"[TTS] VibeVoice batch complete ({len(active_texts)} segments)")
            return self._complete_results(results)

        except Exception as e:
            print(f"[TTS] VibeVoice batched inference failed ({e}), falling back to sequential")

        for i, text in zip(active_indices, active_texts):
            try:
                results[i] = self.synthesize(text, model_name, reference_audio_path, None, voice_description, language)
            except Exception as inner_e:
                print(f"[TTS] Sequential fallback failed for segment {i}: {inner_e}")
                results[i] = self._silent_wav()

        return self._complete_results(results)