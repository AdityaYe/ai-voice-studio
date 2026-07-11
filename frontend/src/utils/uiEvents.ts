


export interface ConfirmOptions {
    title: string;
    message: string;
    confirmLabel?: string;
    cancelLabel?: string;
    variant?: 'danger' | 'info';
}

export type ToastType = 'success' | 'error' | 'info';

export interface ToastEvent {
    id: number;
    message: string;
    type: ToastType;
    duration: number;
}

interface PendingConfirm {
    options: ConfirmOptions;
    resolve: (value: boolean) => void;
}


let confirmListener: ((pending: PendingConfirm | null) => void) | null = null;
let toastListener: ((toast: ToastEvent) => void) | null = null;
let toastCounter = 0;


export function subscribeConfirm(
    listener: (pending: PendingConfirm | null) => void
): () => void {
    confirmListener = listener;
    return () => {
        if (confirmListener === listener) confirmListener = null;
    };
}

export function subscribeToast(listener: (toast: ToastEvent) => void): () => void {
    toastListener = listener;
    return () => {
        if (toastListener === listener) toastListener = null;
    };
}



export function showConfirm(options: ConfirmOptions): Promise<boolean> {
    if (!confirmListener) {
        return Promise.resolve(window.confirm(options.message));
    }
    return new Promise<boolean>((resolve) => {
        confirmListener!({ options, resolve });
    });
}


export function showToast(message: string, type: ToastType = 'info', duration = 3000): void {
    if (!toastListener) {
        return;
    }
    toastCounter += 1;
    toastListener({ id: toastCounter, message, type, duration });
}

export type { PendingConfirm };
