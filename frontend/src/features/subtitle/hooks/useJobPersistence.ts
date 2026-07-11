import { useState, useCallback } from 'react';
import { useJobArchive } from '../../../hooks/useJobArchive';
import type { Job } from '../../../hooks/useJobArchive';


export const useJobPersistence = () => {
    const [loadedJobId, setLoadedJobId] = useState<number | null>(null);
    const { saveJobDraft: saveJobAction, updateJob: updateJobAction } = useJobArchive();

    const updateJob = useCallback(async (jobId: number, updateData: Record<string, unknown>): Promise<Job | null> => {
        return await updateJobAction(jobId, updateData);
    }, [updateJobAction]);

    return {
        loadedJobId,
        setLoadedJobId,
        saveJobAction,
        updateJob
    };
};
