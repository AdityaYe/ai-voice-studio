import re
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).parent.parent.parent
AUDIO_RENDERING_ROOT = REPO_ROOT / "data" / "audio-rendering"


def _slugify(text: str) -> str:
    text = Path(text).stem
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_]+", "-", text.strip())
    text = re.sub(r"-+", "-", text)
    return text[:64].strip("-") or "job"


def get_job_folder(original_filename: str, job_id: int) -> str:
    return f"{_slugify(original_filename)}_{job_id}"


def save_segment_audio(original_filename: str, job_id: int, segment_index: int, wav_bytes: bytes) -> str:
    folder = get_job_folder(original_filename, job_id)
    audio_dir = AUDIO_RENDERING_ROOT / folder
    audio_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{segment_index}.wav"
    (audio_dir / filename).write_bytes(wav_bytes)

    return f"data/audio-rendering/{folder}/{filename}"


def load_segment_audio(rel_path: str) -> bytes:
    return (REPO_ROOT / rel_path).read_bytes()


def is_file_path(audio_url: Optional[str]) -> bool:
    if not audio_url:
        return False
    return not audio_url.startswith(("data:", "blob:", "http:", "https:"))