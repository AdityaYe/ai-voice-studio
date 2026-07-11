import React, { createContext, useContext, useState, useEffect, useMemo } from 'react';
import type { ReactNode } from 'react';


export interface Speaker {
    id: string;
    name: string;
    voiceId: string;
}


interface ScriptContextProps {
    scriptFile: File | null;
    setScriptFile: (file: File | null) => void;
    scriptText: string;
    setScriptText: (text: string) => void;
    speakers: Speaker[];
    setSpeakers: (speakers: Speaker[] | ((prev: Speaker[]) => Speaker[])) => void;
    detectedSpeakers: string[];
    setDetectedSpeakers: (speakers: string[]) => void;
    selectedModel: string;
    setSelectedModel: (model: string) => void;
    selectedLanguage: string;
    setSelectedLanguage: (lang: string) => void;
    voiceDescription: string;
    setVoiceDescription: (desc: string) => void;
    errorMsg: string;
    setErrorMsg: (msg: string) => void;
}

const ScriptContext = createContext<ScriptContextProps | undefined>(undefined);


export const ScriptProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    console.count('Render ScriptProvider');

    const [scriptFile, setScriptFile] = useState<File | null>(null);
    const [scriptText, setScriptText] = useState<string>('');
    const [speakers, setSpeakers] = useState<Speaker[]>([
        { id: '1', name: 'Speaker1', voiceId: '' }
    ]);
    const [detectedSpeakers, setDetectedSpeakers] = useState<string[]>([]);
    const [selectedModel, setSelectedModel] = useState<string>('Qwen3-TTS-12Hz-1.7B-Base');
    const [selectedLanguage, setSelectedLanguage] = useState<string>('Italian');
    const [voiceDescription, setVoiceDescription] = useState<string>('');
    const [errorMsg, setErrorMsg] = useState('');

    
    useEffect(() => {
        if (detectedSpeakers.length > 0) {
            const newSpeakers = detectedSpeakers.map(name => ({
                id: `${name}-${Date.now()}-${Math.random()}`,
                name,
                voiceId: ''
            }));
            setSpeakers(newSpeakers);
        }
    }, [detectedSpeakers]);

    const contextValue = useMemo(() => ({
        scriptFile, setScriptFile,
        scriptText, setScriptText,
        speakers, setSpeakers,
        detectedSpeakers, setDetectedSpeakers,
        selectedModel, setSelectedModel,
        selectedLanguage, setSelectedLanguage,
        voiceDescription, setVoiceDescription,
        errorMsg, setErrorMsg
    }), [
        scriptFile,
        scriptText,
        speakers,
        detectedSpeakers,
        selectedModel,
        selectedLanguage,
        voiceDescription,
        errorMsg
    ]);

    return (
        <ScriptContext.Provider value={contextValue}>
            {children}
        </ScriptContext.Provider>
    );
};


export const useScriptContext = () => {
    const context = useContext(ScriptContext);
    if (context === undefined) {
        throw new Error('useScriptContext must be used within a ScriptProvider');
    }
    return context;
};
