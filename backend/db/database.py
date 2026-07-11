import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from db.models import JobCreate, JobUpdate, JobResponse, SubtitleSegmentData

DB_PATH = Path(__file__).parent.parent / "jobs.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subtitle_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            subtitle_segments TEXT NOT NULL,  -- JSON
            modified_segments TEXT NOT NULL,  -- JSON
            voice_id TEXT NOT NULL,
            voice_name TEXT NOT NULL,
            model_name TEXT NOT NULL,
            group_by_punctuation INTEGER DEFAULT 0,
            notes TEXT,
            audio_url TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            status TEXT DEFAULT 'draft',  -- draft, processing, completed, failed
            language TEXT
        )
    ''')

    try:
        cursor.execute('ALTER TABLE subtitle_jobs ADD COLUMN language TEXT')
    except Exception:
        pass  # Column already exists

    conn.commit()
    conn.close()

def create_job(job_data: JobCreate) -> JobResponse:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    
    def serialize_segments(segments):
        res = []
        for seg in segments:
            if hasattr(seg, 'model_dump'):
                res.append(seg.model_dump())
            elif hasattr(seg, 'dict'):
                res.append(seg.dict())
            else:
                res.append(seg)
        return json.dumps(res)

    try:
        cursor.execute('''
            INSERT INTO subtitle_jobs (
                original_filename, subtitle_segments, modified_segments,
                voice_id, voice_name, model_name, group_by_punctuation,
                notes, created_at, updated_at, status, language
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_data.original_filename,
            serialize_segments(job_data.subtitle_segments),
            serialize_segments(job_data.modified_segments),
            job_data.voice_id,
            job_data.voice_name,
            job_data.model_name,
            1 if job_data.group_by_punctuation else 0,
            job_data.notes,
            now,
            now,
            'draft',
            job_data.language,
        ))
        
        job_id = cursor.lastrowid
        if job_id is None:
            raise RuntimeError("Database did not return an ID for the created job")
        conn.commit()
    except Exception as e:
        print(f"[DB] Create job failed: {e}")
        conn.rollback()
        raise e
    finally:
        conn.close()
    
    created = get_job(job_id)
    if created is None:
        raise RuntimeError(f"Created job #{job_id} could not be retrieved")
    return created

def get_job(job_id: int) -> Optional[JobResponse]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM subtitle_jobs WHERE id = ?', (job_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    return _row_to_job(row)

def get_all_jobs(limit: int = 50, offset: int = 0) -> tuple[list[JobResponse], int]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) FROM subtitle_jobs')
    count_row = cursor.fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    cursor.execute('''
        SELECT * FROM subtitle_jobs
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    ''', (limit, offset))
    rows = cursor.fetchall()
    conn.close()

    jobs = [_row_to_job(row) for row in rows]
    return jobs, total

def update_job(job_id: int, update_data: JobUpdate) -> JobResponse:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    updates = []
    params = []
    
    if update_data.modified_segments is not None:
        updates.append('modified_segments = ?')
        serialized_segments = []
        for seg in update_data.modified_segments:
            if hasattr(seg, 'dict'):
                serialized_segments.append(seg.dict())
            else:
                serialized_segments.append(seg)
        params.append(json.dumps(serialized_segments))
    
    if update_data.notes is not None:
        updates.append('notes = ?')
        params.append(update_data.notes)

    if update_data.language is not None:
        updates.append('language = ?')
        params.append(update_data.language)

    if update_data.voice_id is not None:
        updates.append('voice_id = ?')
        params.append(update_data.voice_id)

    if update_data.model_name is not None:
        updates.append('model_name = ?')
        params.append(update_data.model_name)

    if updates:
        updates.append('updated_at = ?')
        params.append(datetime.now().isoformat())
        
        params.append(job_id)
        
        query = f"UPDATE subtitle_jobs SET {', '.join(updates)} WHERE id = ?"
        try:
            cursor.execute(query, params)
            conn.commit()
        except sqlite3.Error as e:
            print(f"[DB] Update failed: {e}")
    
    conn.close()
    updated = get_job(job_id)
    if updated is None:
        raise ValueError(f"Job #{job_id} not found")
    return updated

def update_job_status(job_id: int, status: str, audio_url: Optional[str] = None) -> JobResponse:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    
    if audio_url:
        cursor.execute('''
            UPDATE subtitle_jobs 
            SET status = ?, audio_url = ?, updated_at = ?
            WHERE id = ?
        ''', (status, audio_url, now, job_id))
    else:
        cursor.execute('''
            UPDATE subtitle_jobs 
            SET status = ?, updated_at = ?
            WHERE id = ?
        ''', (status, now, job_id))
    
    conn.commit()
    conn.close()
    updated = get_job(job_id)
    if updated is None:
        raise ValueError(f"Job #{job_id} not found")
    return updated

def delete_job(job_id: int) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM subtitle_jobs WHERE id = ?', (job_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    
    return success

def _row_to_job(row: tuple[Any, ...]) -> JobResponse:
    return JobResponse(
        id=row[0],
        original_filename=row[1],
        subtitle_segments=[SubtitleSegmentData(**seg) for seg in json.loads(row[2])],
        modified_segments=[SubtitleSegmentData(**seg) for seg in json.loads(row[3])],
        voice_id=row[4],
        voice_name=row[5],
        model_name=row[6],
        group_by_punctuation=bool(row[7]),
        notes=row[8],
        audio_url=row[9],
        created_at=row[10],
        updated_at=row[11],
        status=row[12],
        language=row[13] if len(row) > 13 else None,
    )