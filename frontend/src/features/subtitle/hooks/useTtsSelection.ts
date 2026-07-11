import { useState, useEffect } from 'react';
import type { Voice, Model } from '../../../context/GlobalContext';
import { useGlobalContext } from '../../../context/GlobalContext';


export const useTtsSelection = (voices: Voice[]) => {
    const { models } = useGlobalContext();
    const [selectedVoiceId, setSelectedVoiceId] = useState<string>('');
    const [selectedModel, setSelectedModel] = useState<string>('');
    const [selectedLanguage, setSelectedLanguage] = useState<string>('Italian');

    useEffect(() => {
        if (models.length === 0) return;
        if (selectedModel && models.find(m => m.id === selectedModel)) return;

        const priority = [
            (m: Model) => m.id.includes('Qwen') && m.id.includes('Base'),
            (m: Model) => m.id.includes('Qwen') && m.id.includes('CustomVoice'),
            (m: Model) => m.id.includes('Qwen'),
            (m: Model) => !m.id.includes('Tokenizer'),
            (_: Model) => true,
        ];

        for (const check of priority) {
            const found = models.find(check);
            if (found) {
                setSelectedModel(found.id);
                break;
            }
        }
    }, [models, selectedModel]);

    useEffect(() => {
        if (voices.length > 0 && !selectedVoiceId) {
            setSelectedVoiceId(voices[0].id);
        }
    }, [voices, selectedVoiceId]);

    return {
        selectedVoiceId,
        setSelectedVoiceId,
        selectedModel,
        setSelectedModel,
        selectedLanguage,
        setSelectedLanguage,
    };
};
