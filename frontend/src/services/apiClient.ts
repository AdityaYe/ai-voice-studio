
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';


export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
    const url = `${API_BASE_URL}${path}`;
    const response = await fetch(url, init);
    return response;
}


export async function apiPostForm<T>(path: string, body: FormData): Promise<T> {
    const res = await apiFetch(path, { method: 'POST', body });
    if (!res.ok) {
        const errData = await res.json().catch(() => ({})) as { detail?: string };
        throw new Error(errData.detail || `Request failed: ${res.status}`);
    }
    return res.json() as Promise<T>;
}


export async function apiPostJson<T>(path: string, body: unknown): Promise<T> {
    const res = await apiFetch(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    if (!res.ok) {
        const errData = await res.json().catch(() => ({})) as { detail?: string };
        throw new Error(errData.detail || `Request failed: ${res.status}`);
    }
    return res.json() as Promise<T>;
}


export async function apiGet<T>(path: string): Promise<T> {
    const res = await apiFetch(path);
    if (!res.ok) {
        const errData = await res.json().catch(() => ({})) as { detail?: string };
        throw new Error(errData.detail || `Request failed: ${res.status}`);
    }
    return res.json() as Promise<T>;
}


export function apiStreamUrl(path: string): string {
    return `${API_BASE_URL}${path}`;
}
