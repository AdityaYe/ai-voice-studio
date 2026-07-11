from typing import Any
from pydantic import BaseModel
import srt
import webvtt
import io
import re

class SubtitleSegment(BaseModel):
    index: int
    start_time_ms: int
    end_time_ms: int
    text: str

class ScriptLine(BaseModel):
    speaker: str
    text: str

def _int_value(value: Any, field_name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid subtitle {field_name}: {value!r}") from exc


def parse_subtitles(file_content: str, is_vtt: bool = False) -> list[SubtitleSegment]:
    segments = []
    
    if is_vtt:
        fake_file = io.StringIO(file_content)
        vtt_parser = webvtt.read_buffer(fake_file)
        for idx, caption in enumerate(vtt_parser.captions):
            segments.append(
                SubtitleSegment(
                    index=idx + 1,
                    start_time_ms=int(caption.start_in_seconds * 1000),
                    end_time_ms=int(caption.end_in_seconds * 1000),
                    text=caption.text.strip().replace('\n', ' ')
                )
            )
    else:
        subs = list(srt.parse(file_content))
        for sub in subs:
            segments.append(
                SubtitleSegment(
                    index=_int_value(sub.index, "index"),
                    start_time_ms=int(sub.start.total_seconds() * 1000),
                    end_time_ms=int(sub.end.total_seconds() * 1000),
                    text=sub.content.strip().replace('\n', ' ')
                )
            )
            
    return segments

def parse_script(file_content: str) -> list[ScriptLine]:
    lines = []
    speaker_pattern = re.compile(r'^(?:\[?([^\]:]+)\]?:)\s*(.*)$')
    
    current_speaker = "Speaker1"
    
    for line in file_content.split('\n'):
        line = line.strip()
        if not line:
            continue
            
        match = speaker_pattern.match(line)
        if match:
            speaker_name = match.group(1).strip()
            dialogue = match.group(2).strip()
            if len(speaker_name) < 30 and dialogue:
                current_speaker = speaker_name
            else:
                dialogue = line
        else:
            dialogue = line
            
        if dialogue:
            lines.append(ScriptLine(speaker=current_speaker, text=dialogue))
            
    return lines

def group_subtitles_by_punctuation(segments: list[SubtitleSegment]) -> list[SubtitleSegment]:
    if not segments:
        return []
    
    grouped = []
    current_group = [segments[0]]
    punctuation_pattern = re.compile(r'[.!?;:]+$')
    
    for i in range(1, len(segments)):
        segment = segments[i]
        last_text = current_group[-1].text
        if punctuation_pattern.search(last_text):
            merged_segment = SubtitleSegment(
                index=current_group[0].index,
                start_time_ms=current_group[0].start_time_ms,
                end_time_ms=current_group[-1].end_time_ms,
                text=' '.join([s.text for s in current_group])
            )
            grouped.append(merged_segment)
            current_group = [segment]
        else:
            current_group.append(segment)
    if current_group:
        merged_segment = SubtitleSegment(
            index=current_group[0].index,
            start_time_ms=current_group[0].start_time_ms,
            end_time_ms=current_group[-1].end_time_ms,
            text=' '.join([s.text for s in current_group])
        )
        grouped.append(merged_segment)
    
    return grouped