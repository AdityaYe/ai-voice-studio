from pydub import AudioSegment
import io
import os
import tempfile
from typing import List, Tuple
from .parser import SubtitleSegment, ScriptLine

def _export_audio(audio: AudioSegment, fmt: str) -> bytes:
    if fmt == "wav":
        buf = io.BytesIO()
        audio.export(buf, format="wav")
        return buf.getvalue()

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=f".{fmt}")
    os.close(tmp_fd)
    try:
        audio.export(tmp_path, format=fmt, bitrate="192k")
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def align_subtitles_audio(segments_with_audio: List[Tuple[SubtitleSegment, bytes]], output_format: str = "mp3") -> bytes:
    if not segments_with_audio:
        return b""
        
    master_audio = AudioSegment.empty()
    
    for segment, audio_bytes in segments_with_audio:
        try:
            tts_audio = AudioSegment.from_wav(io.BytesIO(audio_bytes))
            
            current_end_ms = len(master_audio)
            actual_start_ms = max(segment.start_time_ms, current_end_ms)
            
            if actual_start_ms > current_end_ms:
                silence_gap = actual_start_ms - current_end_ms
                master_audio += AudioSegment.silent(duration=silence_gap)
            
            master_audio += tts_audio
                
        except Exception as e:
            print(f"[Aligner] Error processing segment {segment.index}: {e}")
            
    fmt = output_format.lower() if output_format.lower() in ["wav", "mp3"] else "mp3"
    return _export_audio(master_audio, fmt)

def align_script_audio(lines_with_audio: List[bytes], gap_ms: int = 300, output_format: str = "mp3") -> bytes:
    if not lines_with_audio:
        return b""
        
    master_audio = AudioSegment.empty()
    gap_audio = AudioSegment.silent(duration=gap_ms)
    
    for audio_bytes in lines_with_audio:
        try:
            tts_audio = AudioSegment.from_wav(io.BytesIO(audio_bytes))
            master_audio += tts_audio + gap_audio
        except Exception as e:
            print(f"Error parsing script audio: {e}")
            
    fmt = output_format.lower() if output_format.lower() in ["wav", "mp3"] else "mp3"
    return _export_audio(master_audio, fmt)