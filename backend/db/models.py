from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

class SubtitleSegmentData(BaseModel):
    index: int
    start_ms: int
    end_ms: int
    text: str
    is_translated: Optional[bool] = False
    original_text: Optional[str] = None
    audioUrl: Optional[str] = None
    audioBase64: Optional[str] = None
    voice_id: Optional[str] = None
    model_name: Optional[str] = None
    language: Optional[str] = None
    isApproved: Optional[bool] = False
    
    class Config:
        extra = "ignore"

class JobCreate(BaseModel):
    original_filename: str
    subtitle_segments: List[SubtitleSegmentData]
    modified_segments: List[SubtitleSegmentData]
    voice_id: str
    voice_name: str
    model_name: str
    language: Optional[str] = None
    group_by_punctuation: bool = False
    notes: Optional[str] = None

class JobUpdate(BaseModel):
    modified_segments: Optional[List[SubtitleSegmentData]] = None
    notes: Optional[str] = None
    language: Optional[str] = None
    voice_id: Optional[str] = None
    model_name: Optional[str] = None

class JobResponse(BaseModel):
    id: int
    original_filename: str
    subtitle_segments: List[SubtitleSegmentData]
    modified_segments: List[SubtitleSegmentData]
    voice_id: str
    voice_name: str
    model_name: str
    language: Optional[str] = None
    group_by_punctuation: bool
    notes: Optional[str]
    audio_url: Optional[str]
    created_at: str
    updated_at: str
    status: str

class JobLiteResponse(BaseModel):
    id: int
    original_filename: str
    voice_id: str
    voice_name: str
    model_name: str
    group_by_punctuation: bool
    notes: Optional[str]
    audio_url: Optional[str]
    created_at: str
    updated_at: str
    status: str
    has_audio: bool = False
    is_translated: bool = False

class JobListResponse(BaseModel):
    jobs: List[JobResponse]
    total: int