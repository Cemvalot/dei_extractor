const RAW_API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api';

function joinUrl(base: string, path: string): string {
  return `${base.replace(/\/+$/, '')}/${path.replace(/^\/+/, '')}`;
}

const API_BASE_URL = RAW_API_BASE;

export interface TransformOptions {
  year: number;
  keepStrIds: boolean;
  classMapFile?: File | null;
}

interface TransformResult {
  blob: Blob;
  filename: string;
}

export async function runTransform(
  phase1File: File,
  options: TransformOptions
): Promise<TransformResult> {
  const url = joinUrl(API_BASE_URL, '/transform/');

  const formData = new FormData();
  formData.append('phase1', phase1File);
  formData.append('year', String(options.year));
  formData.append('keep_str_ids', String(options.keepStrIds));
  if (options.classMapFile) {
    formData.append('class_map', options.classMapFile);
  }

  const response = await fetch(url, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    let message = `Transform failed with status ${response.status}`;
    try {
      const data = await response.json();
      if (data && typeof data.detail === 'string') {
        message = data.detail;
      }
    } catch {
      // ignore JSON parse errors
    }
    throw new Error(message);
  }

  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : `transform_${options.year}.xlsx`;

  return { blob, filename };
}
export async function runConsumptionsTransform(
  dataFile: File
): Promise<TransformResult> {
  const url = joinUrl(API_BASE_URL, '/transform/consumptions');

  const formData = new FormData();
  formData.append('data_file', dataFile);

  const response = await fetch(url, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    let message = `Consumptions transform failed with status ${response.status}`;
    try {
      const data = await response.json();
      if (data && typeof data.detail === 'string') {
        message = data.detail;
      }
    } catch {
      // ignore JSON parse errors
    }
    throw new Error(message);
  }

  const blob = await response.blob();
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : 'transform_consumptions.xlsx';

  return { blob, filename };
}
