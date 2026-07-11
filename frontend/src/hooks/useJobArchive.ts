import { useState, useCallback } from 'react';
import { jobsApi } from '../services/jobsApi';
import { formatTimeSrt } from '../utils/format';
import { showConfirm, showToast } from '../utils/uiEvents';


export interface Segment {
    index: number;
    start_ms: number;
    end_ms: number;
    text: string;
    is_translated?: boolean;
    original_text?: string | null;
    audioUrl?: string;
}


export interface Job {
    id: number;
    original_filename: string;
    subtitle_segments: Segment[];
    modified_segments: Segment[];
    voice_id: string;
    voice_name: string;
    model_name: string;
    language: string | null;
    group_by_punctuation: boolean;
    notes: string | null;
    audio_url: string | null;
    created_at: string;
    updated_at: string;
    status: string;
}


export function useJobArchive() {
    const [jobs, setJobs] = useState<Job[]>([]);
    const [loading, setLoading] = useState(false);

    
    const loadJobs = useCallback(async () => {
        setLoading(true);
        try {
            const data = await jobsApi.list();
            setJobs(data.jobs);
        } catch (err) {
            console.error('Failed to load jobs:', err);
        } finally {
            setLoading(false);
        }
    }, []);

    
    const deleteJob = useCallback(async (jobId: number) => {
        const confirmed = await showConfirm({
            title: 'Delete Job',
            message: 'Are you sure you want to delete this job?',
            confirmLabel: 'Delete',
            cancelLabel: 'Cancel',
            variant: 'danger',
        });
        if (confirmed) {
            try {
                const res = await jobsApi.delete(jobId);
                if (res.ok) {
                    await loadJobs();
                }
            } catch (err) {
                console.error('Failed to delete job:', err);
            }
        }
    }, [loadJobs]);

    
    const downloadSrt = useCallback((job: Job) => {
        const segments = job.modified_segments || job.subtitle_segments || [];

        if (segments.length === 0) {
            showToast("No segments to download.", 'info');
            return;
        }

        let srtContent = '';
        segments.forEach((seg, i) => {
            const index = i + 1;
            const startTime = formatTimeSrt(seg.start_ms);
            const endTime = formatTimeSrt(seg.end_ms);
            srtContent += `${index}\n${startTime} --> ${endTime}\n${seg.text}\n\n`;
        });

        const blob = new Blob([srtContent], { type: 'text/srt' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${job.original_filename.replace(/\.[^/.]+$/, "")}_translated.srt`;
        a.target = '_blank';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }, []);

    
    const saveJobDraft = useCallback(async (jobData: unknown, silent = false) => {
        try {
            const savedJob = await jobsApi.create(jobData, silent);
            if (savedJob) {
                if (!silent) {
                    showToast(`Job #${savedJob.id} saved as draft!`, 'success');
                }
                await loadJobs();
                return savedJob;
            } else if (!silent) {
                showToast('Failed to save job', 'error');
            }
        } catch (err) {
            console.error('Error saving job:', err);
            if (!silent) showToast('Error saving job', 'error');
        }
        return null;
    }, [loadJobs]);

    
    const updateJob = useCallback(async (jobId: number, updateData: unknown) => {
        try {
            const res = await jobsApi.put(jobId, updateData);
            if (res.ok) {
                const updatedJob: Job = await res.json();
                setJobs(prev => prev.map(j => j.id === jobId ? updatedJob : j));
                return updatedJob;
            } else {
                const error = await res.json();
                console.error('Update failed:', error);
            }
        } catch (err) {
            console.error('Error updating job:', err);
        }
        return null;
    }, []);

    return {
        jobs,
        loading,
        loadJobs,
        deleteJob,
        downloadSrt,
        saveJobDraft,
        updateJob
    };
}
