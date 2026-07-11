import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { ToastContainer } from '../components/ui/ToastNotification';
import {
    subscribeConfirm,
    subscribeToast,
    type ConfirmOptions,
    type PendingConfirm,
    type ToastEvent,
    type ToastType,
} from '../utils/uiEvents';


interface UIContextProps {
    
    showConfirm: (options: ConfirmOptions) => Promise<boolean>;
    
    showToast: (message: string, type?: ToastType, duration?: number) => void;
}

const UIContext = createContext<UIContextProps | null>(null);



export const UIProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [pendingConfirm, setPendingConfirm] = useState<PendingConfirm | null>(null);
    const [toasts, setToasts] = useState<ToastEvent[]>([]);

    useEffect(() => {
        const unsubConfirm = subscribeConfirm((pending) => {
            setPendingConfirm(pending);
        });
        const unsubToast = subscribeToast((toast) => {
            setToasts((prev) => [...prev, toast]);
        });
        return () => {
            unsubConfirm();
            unsubToast();
        };
    }, []);

    const handleConfirm = useCallback(() => {
        pendingConfirm?.resolve(true);
        setPendingConfirm(null);
    }, [pendingConfirm]);

    const handleCancel = useCallback(() => {
        pendingConfirm?.resolve(false);
        setPendingConfirm(null);
    }, [pendingConfirm]);

    const dismissToast = useCallback((id: number) => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
    }, []);

    const showConfirm = useCallback((options: ConfirmOptions): Promise<boolean> => {
        return new Promise<boolean>((resolve) => {
            setPendingConfirm({ options, resolve });
        });
    }, []);

    const showToast = useCallback(
        (message: string, type: ToastType = 'info', duration = 3000) => {
            setToasts((prev) => [
                ...prev,
                { id: Date.now() + Math.random(), message, type, duration },
            ]);
        },
        []
    );

    return (
        <UIContext.Provider value={{ showConfirm, showToast }}>
            {children}

            
            {pendingConfirm && (
                <ConfirmDialog
                    isOpen={true}
                    {...pendingConfirm.options}
                    onConfirm={handleConfirm}
                    onCancel={handleCancel}
                />
            )}

            
            <ToastContainer toasts={toasts} onDismiss={dismissToast} />
        </UIContext.Provider>
    );
};



export function useUIContext(): UIContextProps {
    const ctx = useContext(UIContext);
    if (!ctx) {
        throw new Error('useUIContext must be used within a UIProvider');
    }
    return ctx;
}
