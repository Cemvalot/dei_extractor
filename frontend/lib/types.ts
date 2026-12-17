export type Language = 'en' | 'gr';

export interface ProcessOptions {
  apply_filter: boolean;
  verbose: boolean;
  language: Language;
}

export interface RunInfo {
  id?: string;
  status: 'idle' | 'running' | 'done' | 'error';
  progress: number;
  stage?: string;
  message?: string;
  logs: string[];
}

export interface RunHistoryItem {
  run_id: string;
  createdAt: string;
  options: ProcessOptions;
}

export interface ExtractorState {
  files: File[];
  options: ProcessOptions;
  run: RunInfo;
  history: RunHistoryItem[];
}
