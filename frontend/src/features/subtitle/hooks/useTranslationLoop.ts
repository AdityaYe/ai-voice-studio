import { useSubtitleContext } from '../context/SubtitleContext';
import { useTranslationContext } from '../context/TranslationContext';
import { translationApi } from '../../../services/translationApi';
import { showToast } from '../../../utils/uiEvents';


export const useTranslationLoop = () => {
    const {
        subtitleSegments,
        setSubtitleSegments,
        subtitleFile,
        setSubtitleFile,
        saveJobDraft
    } = useSubtitleContext();

    const {
        selectedOllamaModel,
        setIsTranslating,
        setHasStartedTranslation,
        setIsPausing,
        isPausedRef,
        setTranslationProgress,
        setTranslationLogs,
        setEstimatedTimeRemaining,
        setPreviousOriginalText,
        setPreviousTranslatedText,
        setCurrentOriginalText,
        setCurrentTranslatedText
    } = useTranslationContext();

    
    const stopTranslation = () => {
        setIsPausing(true);
        isPausedRef.current = true;
    };

    
    const runTranslationLoop = async (customPrompt: string, sourceCode: string = 'eng_Latn', targetCode: string = 'ita_Latn') => {
        setIsTranslating(true);
        setHasStartedTranslation(true);
        setIsPausing(false);
        isPausedRef.current = false;
        setTranslationProgress(0);
        setTranslationLogs([]);
        setEstimatedTimeRemaining(null);

        const addTransLog = (msg: string) => {
            const time = new Date().toLocaleTimeString();
            setTranslationLogs(prev => [...prev, `[${time}] ${msg}`]);
        };

        addTransLog(`Starting translation (${sourceCode} -> ${targetCode}) using ${selectedOllamaModel}...`);

        try {
            const totalSegments = subtitleSegments.length;
            const CHUNK_SIZE = 10;
            let processedSegments = 0;
            const updatedSegments = [...subtitleSegments];

            for (let i = 0; i < totalSegments; i += CHUNK_SIZE) {
                if (isPausedRef.current) {
                    addTransLog("⏸ Translation paused by user.");
                    setIsTranslating(false);
                    setIsPausing(false);
                    return;
                }

                const chunk = subtitleSegments.slice(i, i + CHUNK_SIZE);
                addTransLog(`Translating segments ${i + 1} to ${Math.min(i + CHUNK_SIZE, totalSegments)}...`);

                const fd = new FormData();
                fd.append('segments_json', JSON.stringify(chunk));
                fd.append('target_language', targetCode);
                fd.append('source_language', sourceCode);
                fd.append('model_name', selectedOllamaModel);

                if (customPrompt.trim()) {
                    fd.append('custom_prompt', customPrompt.trim());
                }

                const data = await translationApi.translateBatch(fd);
                const translatedChunk = data.segments;

                for (let j = 0; j < translatedChunk.length; j++) {
                    updatedSegments[i + j] = translatedChunk[j];
                }

                if (translatedChunk.length > 0) {
                    const lastTrans = translatedChunk[translatedChunk.length - 1];
                    setPreviousOriginalText(lastTrans.original_text || '');
                    setCurrentOriginalText(lastTrans.original_text || '');
                    setPreviousTranslatedText(lastTrans.text || '');
                    setCurrentTranslatedText(lastTrans.text || '');
                }

                processedSegments += chunk.length;
                const progress = Math.round((processedSegments / totalSegments) * 100);
                setTranslationProgress(progress);

                setSubtitleSegments([...updatedSegments]);
            }

            setTranslationProgress(100);
            addTransLog(`✓ All ${totalSegments} segments translated successfully.`);

            const baseName = subtitleFile ? subtitleFile.name.replace(/\.[^/.]+$/, "") : "translated_subtitles";
            const newFilename = `${baseName}_${targetCode}.srt`;
            const translatedFile = new File([], newFilename, { type: 'text/plain' });
            setSubtitleFile(translatedFile);

            saveJobDraft(`Fully translated to ${targetCode} (Offline)`, updatedSegments, newFilename);
            
            setTimeout(() => {
                showToast(`Translation to ${targetCode} complete! Saved to Job Archive.`, 'success');
                setIsTranslating(false);
            }, 500);

        } catch (e) {
            console.error(e);
            addTransLog(`✗ Error during translation: ${String(e)}`);
            setIsTranslating(false);
            showToast(`Translation error: ${String(e)}`, 'error');
        }
    };

    return { runTranslationLoop, stopTranslation };
};
