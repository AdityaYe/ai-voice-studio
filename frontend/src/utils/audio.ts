


export function base64ToBlob(base64: string, mimeType = 'audio/wav'): Blob {
    const binaryString = atob(base64);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
    }
    return new Blob([bytes], { type: mimeType });
}


export function base64ToBlobUrl(base64: string, mimeType = 'audio/wav'): string {
    return URL.createObjectURL(base64ToBlob(base64, mimeType));
}


export function revokeAudioUrl(url: string | null | undefined): void {
    if (url && url.startsWith('blob:')) {
        URL.revokeObjectURL(url);
    }
}


export function serializeAudioUrl(url: string | undefined | null): string | null {
    if (!url || url.startsWith('blob:')) return null;
    if (url.includes('/audio-files/')) {
        return 'data/audio-rendering/' + url.split('/audio-files/')[1];
    }
    return url;
}


export function filePathToHttpUrl(filePath: string, apiBaseUrl: string): string {
    if (filePath.startsWith('data/audio-rendering/')) {
        return `${apiBaseUrl}/audio-files/${filePath.replace('data/audio-rendering/', '')}`;
    }
    return filePath;
}
