import os
import torch
from typing import Any, Optional, Protocol, cast
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from core.config import TRANSLATION_MODELS_DIR

NLLB_LANG_MAP = {
    "English": "eng_Latn",
    "Italian": "ita_Latn",
    "French": "fra_Latn",
    "German": "deu_Latn",
    "Spanish": "spa_Latn",
    "Portuguese": "por_Latn",
    "Chinese": "zho_Hans",
    "Japanese": "jpn_Jpan",
    "Korean": "kor_Hang",
    "Russian": "rus_Cyrl",
    "Arabic": "ara_Arab"
}


class _TranslatorModel(Protocol):
    def to(self, device: str) -> "_TranslatorModel": ...
    def generate(self, **kwargs: Any) -> Any: ...


class _TranslatorTokenizer(Protocol):
    src_lang: str | None

    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...
    def convert_tokens_to_ids(self, token: str) -> int: ...
    def batch_decode(self, tokens: Any, skip_special_tokens: bool = True) -> list[str]: ...

class InternalTranslator:
    _instance: Optional["InternalTranslator"] = None
    model: _TranslatorModel | None
    tokenizer: _TranslatorTokenizer | None
    current_model_name: str | None
    device: str | None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(InternalTranslator, cls).__new__(cls)
            cls._instance.model = None
            cls._instance.tokenizer = None
            cls._instance.current_model_name = None
            cls._instance.device = None # Delay detection
        return cls._instance

    def _get_device(self) -> str:
        if self.device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"[Translator] Using device: {self.device}")
        return self.device

    def _load_model(self, model_folder: str = "NLLB-200-Distilled-600M"):
        device = self._get_device()
        if self.model is not None and self.current_model_name == model_folder:
            return

        model_path = TRANSLATION_MODELS_DIR / model_folder
        
        if not model_path.exists() and model_folder == "NLLB-200-Distilled-600M":
            model_name = "facebook/nllb-200-distilled-600M"
        else:
            model_name = str(model_path)
        
        print(f"[Translator] Loading NLLB-200 engine ({model_folder}) on {device}...")
        try:
            if self.model is not None:
                del self.model
                del self.tokenizer
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

            self.tokenizer = cast(_TranslatorTokenizer, AutoTokenizer.from_pretrained(model_name))
            self.model = cast(_TranslatorModel, AutoModelForSeq2SeqLM.from_pretrained(
                model_name,
                dtype=torch.float16 if device == "cuda" else torch.float32,
            ).to(device))
            self.current_model_name = model_folder
            print(f"[Translator] Engine {model_folder} ready.")
        except Exception as e:
            print(f"[Translator] Error loading engine: {e}")
            raise RuntimeError(f"Failed to load translation model: {e}")

    def _require_loaded(self) -> tuple[_TranslatorModel, _TranslatorTokenizer]:
        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Translation model is not loaded")
        return self.model, self.tokenizer

    def translate(self, text: str, target_lang: str, source_lang: str = "English", model_name: str = "NLLB-200-Distilled-600M") -> str:
        if not text or not text.strip():
            return text

        self._load_model(model_name)
        device = self._get_device()
        model, tokenizer = self._require_loaded()
        
        src_code = NLLB_LANG_MAP.get(source_lang, source_lang)
        tgt_code = NLLB_LANG_MAP.get(target_lang, target_lang)
        
        try:
            tokenizer.src_lang = src_code
            
            inputs = tokenizer(text, return_tensors="pt").to(device)
            
            tgt_lang_id = tokenizer.convert_tokens_to_ids(tgt_code)
            
            translated_tokens = model.generate(
                **inputs,
                forced_bos_token_id=tgt_lang_id,
                max_length=512
            )
            
            result = tokenizer.batch_decode(translated_tokens, skip_special_tokens=True)[0]
            return result
        except Exception as e:
            print(f"[Translator] Translation error: {e}")
            return text

    def translate_batch(self, texts: list[str], target_lang: str, source_lang: str = "English", model_name: str = "NLLB-200-Distilled-600M") -> list[str]:
        if not texts:
            return []

        self._load_model(model_name)
        device = self._get_device()
        model, tokenizer = self._require_loaded()
        src_code = NLLB_LANG_MAP.get(source_lang, source_lang)
        tgt_code = NLLB_LANG_MAP.get(target_lang, target_lang)
        
        try:
            tokenizer.src_lang = src_code
            
            inputs = tokenizer(texts, padding=True, return_tensors="pt").to(device)
            
            tgt_lang_id = tokenizer.convert_tokens_to_ids(tgt_code)
            
            translated_tokens = model.generate(
                **inputs,
                forced_bos_token_id=tgt_lang_id,
                max_length=512
            )
            return tokenizer.batch_decode(translated_tokens, skip_special_tokens=True)
        except Exception as e:
            print(f"[Translator] Batch translation error: {e}")
            return texts

translator = InternalTranslator()