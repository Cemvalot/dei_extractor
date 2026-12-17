export class ApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

// Frontend constraints (kept in sync with backend defaults in webapp/server/routers/jobs.py)
export const MAX_FILES = 50; // matches MAX_FILES env default
export const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB per file (UI limit)
export const MAX_TOTAL_SIZE = 100 * 1024 * 1024; // 100MB total (matches MAX_UPLOAD_MB default)
export const ALLOWED_TYPES = ['application/pdf', 'application/zip'];

export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const k = 1024;
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  const value = bytes / Math.pow(k, i);
  return `${value.toFixed(1)} ${units[i]}`;
}

const RAW_API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api';

function joinUrl(base: string, path: string): string {
  return `${base.replace(/\/+$/, '')}/${path.replace(/^\/+/, '')}`;
}

const API_BASE_URL = RAW_API_BASE;

interface ProgressEventPayload {
  percentage?: number;
  message?: string;
  run_id?: string;
  download_ready?: boolean;
  filename?: string;
}

export async function processFilesWithProgress(
  files: File[],
  options: {
    apply_filter: boolean;
    verbose: boolean;
    language: string;
  },
  onProgress: (event: {
    progress: number;
    stage?: string;
    message?: string;
    run_id?: string;
  }) => void,
  onError?: (error: ApiError) => void
): Promise<void> {
  const url = joinUrl(API_BASE_URL, '/jobs/progress');

  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));
  formData.append('apply_filter', String(options.apply_filter));
  formData.append('verbose', String(options.verbose));
  formData.append('language', options.language);

  const response = await fetch(url, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok || !response.body) {
    const message = `Request failed with status ${response.status}`;
    const error = new ApiError(message, response.status);
    if (onError) onError(error);
    throw error;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf('\n\n');
    while (boundary !== -1) {
      const chunk = buffer.slice(0, boundary).trim();
      buffer = buffer.slice(boundary + 2);

      if (chunk.startsWith('data:')) {
        const jsonStr = chunk.slice(5).trim();
        try {
          const payload: ProgressEventPayload = JSON.parse(jsonStr);
          const progress = payload.percentage ?? 0;
          const message = payload.message;

          onProgress({
            progress,
            stage: undefined,
            message,
            run_id: payload.run_id,
          });
        } catch (e) {
          console.error('Failed to parse progress event', e, chunk);
        }
      }

      boundary = buffer.indexOf('\n\n');
    }
  }
}

export async function downloadZip(runId: string): Promise<void> {
  // Backend download endpoint lives under /api/jobs/download/{run_id}
  const url = joinUrl(API_BASE_URL, `/jobs/download/${encodeURIComponent(runId)}`);

  const response = await fetch(url);

  if (!response.ok) {
    let message = `Download failed with status ${response.status}`;
    try {
      const data = await response.json();
      if (data && typeof data.detail === 'string') {
        message = data.detail;
      }
    } catch {
      // ignore JSON parse errors
    }

    throw new ApiError(message, response.status);
  }

  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : `dei_extractor_${runId}.zip`;

  const urlObject = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = urlObject;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  // Give WebView2 time to hand the blob URL to its download handler.
  window.setTimeout(() => window.URL.revokeObjectURL(urlObject), 1000);
}
