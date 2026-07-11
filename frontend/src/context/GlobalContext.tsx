import { createContext, useContext, useState, useEffect, useCallback, useMemo, useRef } from 'react';
import type { ReactNode } from 'react';
import { useSystemInfo } from '../hooks/useSystemInfo';
import type { SystemInfoData } from '../hooks/useSystemInfo';
import { ttsApi } from '../services/ttsApi';
import { systemApi } from '../services/systemApi';


export type AppMode = 'subtitle' | 'script';


export type ConnectionStatus = 'connecting' | 'connected' | 'error';


export interface Voice {
    id: string;
    filename: string;
    language: string;
    accent: string;
    name: string;
    gender: string;
    transcription?: string | null;
}


export interface Model {
    id: string;
    name: string;
    engine: 'vibevoice' | 'qwen';
    supports_voice_design: boolean;
}


interface GlobalContextProps {
    appMode: AppMode;
    setAppMode: (mode: AppMode) => void;
    isProcessing: boolean;
    setIsProcessing: (processing: boolean) => void;
    audioUrl: string | null;
    setAudioUrl: (url: string | null) => void;
    systemInfo: SystemInfoData | null;
    fetchSystemInfo: () => Promise<void>;
    connectionStatus: ConnectionStatus;
    isLoadingSystemInfo: boolean;
    systemInfoError: string | null;
    isBackendReady: boolean;
    
    voices: Voice[];
    models: Model[];
    isLoadingTtsData: boolean;
    refreshTtsData: () => Promise<void>;
}

const GlobalContext = createContext<GlobalContextProps | undefined>(undefined);


export function GlobalProvider({ children, skipPolling = false }: { children: ReactNode, skipPolling?: boolean }) {
    const [appMode, setAppMode] = useState<AppMode>('subtitle');
    const [isProcessing, setIsProcessing] = useState(false);
    const [audioUrl, setAudioUrl] = useState<string | null>(null);
    const [isBackendReady, setIsBackendReady] = useState(skipPolling);
    
    const [voices, setVoices] = useState<Voice[]>([]);
    const [models, setModels] = useState<Model[]>([]);
    const [isLoadingTtsData, setIsLoadingTtsData] = useState(false);

    const { systemInfo, isLoading: isLoadingSystemInfo, error: systemInfoError, fetchSystemInfo } = useSystemInfo();

    const connectionStatus: ConnectionStatus = !isBackendReady ? 'connecting' : systemInfoError ? 'error' : 'connected';

    
    const refreshTtsData = useCallback(async () => {
        setIsLoadingTtsData(true);
        try {
            const [vData, mData] = await Promise.all([
                ttsApi.getVoices(),
                ttsApi.getModels()
            ]);
            
            if (vData.voices) setVoices(vData.voices);
            if (mData.models) setModels(mData.models);
        } catch (err) {
            console.error("Failed to fetch global TTS data:", err);
        } finally {
            setIsLoadingTtsData(false);
        }
    }, []);

    const initializeAppData = useCallback(async () => {
        await Promise.all([
            fetchSystemInfo(),
            refreshTtsData()
        ]);
    }, [fetchSystemInfo, refreshTtsData]);

    useEffect(() => {
        if (skipPolling) return;

        let isMounted = true;
        let pollInterval: ReturnType<typeof setInterval> | undefined;
        let isChecking = false;

        const checkStatus = async () => {
            if (isChecking) return;
            isChecking = true;
            try {
                const data = await systemApi.getStatus();
                if (data.status === 'ready' && isMounted) {
                    setIsBackendReady(true);
                    if (pollInterval) clearInterval(pollInterval);
                }
            } catch (e) {
                if (isMounted) setIsBackendReady(false);
            } finally {
                isChecking = false;
            }
        };

        checkStatus(); 
        pollInterval = setInterval(checkStatus, 3000);

        return () => {
            isMounted = false;
            if (pollInterval) clearInterval(pollInterval);
        };
    }, [skipPolling]);

    useEffect(() => {
        if (!isBackendReady && isProcessing) {
            setIsProcessing(false);
            setAudioUrl(null);
        }
    }, [isBackendReady, isProcessing]);

    const hasInitialized = useRef(false);
    const hasTriggeredInitialization = useRef(false);

    useEffect(() => {
        if (isBackendReady && !hasTriggeredInitialization.current) {
            hasTriggeredInitialization.current = true;
            initializeAppData().then(() => {
                hasInitialized.current = true;
            });
        }
    }, [isBackendReady, initializeAppData]);

    const contextValue = useMemo(() => ({
        appMode,
        setAppMode,
        isProcessing,
        setIsProcessing,
        audioUrl,
        setAudioUrl,
        systemInfo,
        fetchSystemInfo,
        connectionStatus,
        isLoadingSystemInfo,
        systemInfoError,
        isBackendReady,
        voices,
        models,
        isLoadingTtsData,
        refreshTtsData
    }), [
        appMode,
        isProcessing,
        audioUrl,
        systemInfo,
        fetchSystemInfo,
        connectionStatus,
        isLoadingSystemInfo,
        systemInfoError,
        isBackendReady,
        voices,
        models,
        isLoadingTtsData,
        refreshTtsData
    ]);

    return (
        <GlobalContext.Provider value={contextValue}>
            {children}
        </GlobalContext.Provider>
    );
}


export function useGlobalContext() {
    const context = useContext(GlobalContext);
    if (context === undefined) {
        throw new Error('useGlobalContext must be used within a GlobalProvider');
    }
    return context;
}
