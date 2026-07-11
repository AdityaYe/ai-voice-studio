import { useState, useRef, useCallback } from 'react';
import type { Dispatch, SetStateAction } from 'react';


export const useActivityLogs = () => {
    const [activityLogs, setActivityLogs] = useState<string[]>([]);
    const [showLogsModal, setShowLogsModal] = useState(false);
    const lastLogRef = useRef<string>('');

    const addLog = useCallback((message: string) => {
        if (message === lastLogRef.current) return;
        lastLogRef.current = message;
        const timestamp = new Date().toLocaleTimeString();
        setActivityLogs(prev => [...prev, `[${timestamp}] ${message}`]);
    }, []);

    const clearLogs = useCallback(() => {
        setActivityLogs([]);
        lastLogRef.current = '';
    }, []);

    return {
        activityLogs,
        setActivityLogs: setActivityLogs as Dispatch<SetStateAction<string[]>>,
        showLogsModal,
        setShowLogsModal,
        addLog,
        clearLogs,
    };
};
