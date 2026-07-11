import { createContext, useContext, useState, useRef, useEffect, useMemo, useCallback } from 'react';
import type { ReactNode, MutableRefObject, Dispatch, SetStateAction, FC } from 'react';
import { translationApi } from '../../../services/translationApi';


export interface TranslationContextProps {
    sourceLanguage: string;
    setSourceLanguage: (l: string) => void;
    targetLanguage: string;
    setTargetLanguage: (l: string) => void;
    ollamaModels: string[];
    selectedOllamaModel: string;
    setSelectedOllamaModel: (m: string) => void;

    isTranslating: boolean;
    setIsTranslating: (b: boolean) => void;
    isPausedRef: MutableRefObject<boolean>;
    translationProgress: number;
    setTranslationProgress: Dispatch<SetStateAction<number>>;
    showTranslationModal: boolean;
    setShowTranslationModal: (b: boolean) => void;
    translationLogs: string[];
    setTranslationLogs: Dispatch<SetStateAction<string[]>>;
    currentOriginalText: string;
    setCurrentOriginalText: (t: string) => void;
    currentTranslatedText: string;
    setCurrentTranslatedText: (t: string) => void;
    previousOriginalText: string;
    setPreviousOriginalText: (t: string) => void;
    previousTranslatedText: string;
    setPreviousTranslatedText: (t: string) => void;
    estimatedTimeRemaining: number | null;
    setEstimatedTimeRemaining: Dispatch<SetStateAction<number | null>>;
    isPausing: boolean;
    setIsPausing: (b: boolean) => void;
    hasStartedTranslation: boolean;
    setHasStartedTranslation: (b: boolean) => void;
    
    refreshOllamaModels: () => Promise<void>;
    isLoadingModels: boolean;
}

const TranslationContext = createContext<TranslationContextProps | undefined>(undefined);


export const TranslationProvider: FC<{ children: ReactNode }> = ({ children }) => {
    const [sourceLanguage, setSourceLanguage] = useState<string>('English');
    const [targetLanguage, setTargetLanguage] = useState<string>('Italian');
    const [ollamaModels, setOllamaModels] = useState<string[]>([]);
    const [selectedOllamaModel, setSelectedOllamaModel] = useState<string>('');
    const [isLoadingModels, setIsLoadingModels] = useState(false);

    const [isTranslating, setIsTranslating] = useState(false);
    const isPausedRef = useRef(false);
    const [translationProgress, setTranslationProgress] = useState(0);
    const [showTranslationModal, setShowTranslationModal] = useState(false);
    const [translationLogs, setTranslationLogs] = useState<string[]>([]);
    const [currentOriginalText, setCurrentOriginalText] = useState('');
    const [currentTranslatedText, setCurrentTranslatedText] = useState('');
    const [previousOriginalText, setPreviousOriginalText] = useState('');
    const [previousTranslatedText, setPreviousTranslatedText] = useState('');
    const [estimatedTimeRemaining, setEstimatedTimeRemaining] = useState<number | null>(null);
    const [isPausing, setIsPausing] = useState(false);
    const [hasStartedTranslation, setHasStartedTranslation] = useState(false);

    
    const refreshOllamaModels = useCallback(async () => {
        setIsLoadingModels(true);
        try {
            const data = await translationApi.getOllamaModels();
            if (data.models && data.models.length > 0) {
                setOllamaModels(data.models);
                setSelectedOllamaModel(data.models[0]);
            }
        } catch (err) {
            console.error('Failed to load translation models:', err);
        } finally {
            setIsLoadingModels(false);
        }
    }, []);

    useEffect(() => {
        if (!hasStartedTranslation) {
            refreshOllamaModels();
        }
    }, [refreshOllamaModels, hasStartedTranslation]);

    const contextValue = useMemo(() => ({
        sourceLanguage, setSourceLanguage,
        targetLanguage, setTargetLanguage,
        ollamaModels, selectedOllamaModel, setSelectedOllamaModel,
        isTranslating, setIsTranslating,
        isPausedRef,
        translationProgress, setTranslationProgress,
        showTranslationModal, setShowTranslationModal,
        translationLogs, setTranslationLogs,
        currentOriginalText, setCurrentOriginalText,
        currentTranslatedText, setCurrentTranslatedText,
        previousOriginalText, setPreviousOriginalText,
        previousTranslatedText, setPreviousTranslatedText,
        estimatedTimeRemaining, setEstimatedTimeRemaining,
        isPausing, setIsPausing,
        hasStartedTranslation, setHasStartedTranslation,
        refreshOllamaModels, isLoadingModels
    }), [
        sourceLanguage,
        targetLanguage,
        ollamaModels,
        selectedOllamaModel,
        isTranslating,
        translationProgress,
        showTranslationModal,
        translationLogs,
        currentOriginalText,
        currentTranslatedText,
        previousOriginalText,
        previousTranslatedText,
        estimatedTimeRemaining,
        isPausing,
        hasStartedTranslation,
        refreshOllamaModels,
        isLoadingModels
    ]);

    return (
        <TranslationContext.Provider value={contextValue}>
            {children}
        </TranslationContext.Provider>
    );
};


export const useTranslationContext = () => {
    const context = useContext(TranslationContext);
    if (context === undefined) {
        throw new Error('useTranslationContext must be used within a TranslationProvider');
    }
    return context;
};
