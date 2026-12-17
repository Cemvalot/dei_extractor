import { Language } from './types';

type TranslationKey =
  | 'appName'
  | 'appSubtitle'
  | 'privacyNote'
  | 'languageSwitch'
  | 'optionsTitle'
  | 'languageDesc'
  | 'language'
  | 'applyFilter'
  | 'applyFilterDesc'
  | 'verbose'
  | 'verboseDesc'
  | 'uploadTitle'
  | 'uploadSubtitle'
  | 'uploadButton'
  | 'uploadAccepted'
  | 'uploadMaxSize'
  | 'uploadMaxFiles'
  | 'filesSelected'
  | 'clearAll'
  | 'errorTotalSize'
  | 'totalSize'
  | 'removeFile'
  | 'noFilesSelected'
  | 'errorNoFiles'
  | 'errorUnknown'
  | 'processTitle'
  | 'processButton'
  | 'processing'
  | 'done'
  | 'retry'
  | 'download'
  | 'progressTitle'
  | 'stage'
  | 'message'
  | 'logs'
  | 'historyTitle'
  | 'historyEmpty'
  | 'historyDownload'
  | 'noDataFileSelected'
  | 'transformError'
  | 'consumptionsTransform'
  | 'consumptionsTransformDescription'
  | 'dataFileLabel'
  | 'dataFileAccepted'
  | 'transformProcessing'
  | 'transformButton';

const translations: Record<Language, Record<TranslationKey, string>> = {
  gr: {
    appName: 'Energy Data Transformation Engine (EDTE)',
    appSubtitle: 'Μηχανή μετασχηματισμού και ανάλυσης ενεργειακών δεδομένων',
    privacyNote: 'Τα αρχεία σας δεν αποθηκεύονται στον διακομιστή.',
    languageSwitch: 'Αλλαγή γλώσσας',
    optionsTitle: 'Επιλογές επεξεργασίας',
    languageDesc: 'Επιλέξτε τη γλώσσα των αποτελεσμάτων.',
    language: 'Γλώσσα',
    applyFilter: 'Εφαρμογή φίλτρου',
    applyFilterDesc: 'Φιλτράρει τα αποτελέσματα σύμφωνα με συγκεκριμένα κριτήρια.',
    verbose: 'Λεπτομερής καταγραφή',
    verboseDesc: 'Εμφάνιση αναλυτικών μηνυμάτων κατά την επεξεργασία.',
    uploadTitle: 'Μεταφόρτωση αρχείων',
    uploadSubtitle: 'Σύρετε και αφήστε ή επιλέξτε αρχεία από τον υπολογιστή σας.',
    uploadButton: 'Επιλογή αρχείων',
    uploadAccepted: 'Δεκτά αρχεία',
    uploadMaxSize: 'Μέγιστο μέγεθος 10MB ανά αρχείο',
    uploadMaxFiles: 'Έως 10 αρχεία',
    filesSelected: 'αρχεία επιλέχθηκαν',
    clearAll: 'Καθαρισμός όλων',
    errorTotalSize: 'Το συνολικό μέγεθος αρχείων ξεπερνά το επιτρεπτό όριο.',
    totalSize: 'Συνολικό μέγεθος',
    removeFile: 'Αφαίρεση αρχείου',
    noFilesSelected: 'Δεν έχουν επιλεγεί αρχεία.',
    errorNoFiles: 'Παρακαλώ προσθέστε τουλάχιστον ένα αρχείο.',
    errorUnknown: 'Παρουσιάστηκε άγνωστο σφάλμα. Προσπαθήστε ξανά.',
    processTitle: 'Επεξεργασία',
    processButton: 'Έναρξη επεξεργασίας',
    processing: 'Γίνεται επεξεργασία...',
    done: 'Ολοκληρώθηκε',
    retry: 'Επανάληψη',
    download: 'Λήψη',
    progressTitle: 'Πρόοδος',
    stage: 'Στάδιο',
    message: 'Μήνυμα',
    logs: 'Καταγραφές',
    historyTitle: 'Ιστορικό εκτελέσεων',
    historyEmpty: 'Δεν υπάρχουν προηγούμενες εκτελέσεις.',
    historyDownload: 'Λήψη',
    noDataFileSelected: 'Δεν έχει επιλεγεί αρχείο δεδομένων.',
    transformError: 'Παρουσιάστηκε σφάλμα κατά τον μετασχηματισμό.',
    consumptionsTransform: 'Μετασχηματισμός καταναλώσεων',
    consumptionsTransformDescription: 'Μετατρέψτε τα αρχεία κατανάλωσης σε μορφή κατάλληλη για ανάλυση.',
    dataFileLabel: 'Αρχείο δεδομένων',
    dataFileAccepted: 'Δεκτά αρχεία CSV ή Excel',
    transformProcessing: 'Γίνεται μετασχηματισμός...',
    transformButton: 'Εκτέλεση μετασχηματισμού',
  },
  en: {
    appName: 'Energy Data Transformation Engine (EDTE)',
    appSubtitle: 'Engine for transforming and analyzing energy data',
    privacyNote: 'Your files are not stored on the server.',
    languageSwitch: 'Switch language',
    optionsTitle: 'Processing options',
    languageDesc: 'Select the language of the results.',
    language: 'Language',
    applyFilter: 'Apply filter',
    applyFilterDesc: 'Filter results according to specific criteria.',
    verbose: 'Verbose logging',
    verboseDesc: 'Show detailed messages during processing.',
    uploadTitle: 'Upload files',
    uploadSubtitle: 'Drag and drop or select files from your computer.',
    uploadButton: 'Choose files',
    uploadAccepted: 'Accepted files',
    uploadMaxSize: 'Maximum size 10MB per file',
    uploadMaxFiles: 'Up to 10 files',
    filesSelected: 'files selected',
    clearAll: 'Clear all',
    errorTotalSize: 'Total file size exceeds the allowed limit.',
    totalSize: 'Total size',
    removeFile: 'Remove file',
    noFilesSelected: 'No files selected.',
    errorNoFiles: 'Please add at least one file.',
    errorUnknown: 'An unknown error occurred. Please try again.',
    processTitle: 'Processing',
    processButton: 'Start processing',
    processing: 'Processing...',
    done: 'Done',
    retry: 'Retry',
    download: 'Download',
    progressTitle: 'Progress',
    stage: 'Stage',
    message: 'Message',
    logs: 'Logs',
    historyTitle: 'Run history',
    historyEmpty: 'No previous runs.',
    historyDownload: 'Download',
    noDataFileSelected: 'No data file selected.',
    transformError: 'An error occurred during transformation.',
    consumptionsTransform: 'Consumptions transform',
    consumptionsTransformDescription: 'Transform consumption files into an analysis‑ready format.',
    dataFileLabel: 'Data file',
    dataFileAccepted: 'Accepted CSV or Excel files',
    transformProcessing: 'Transforming...',
    transformButton: 'Run transform',
  },
};

const LANGUAGE_STORAGE_KEY = 'dei-extractor-language';

export function getCurrentLanguage(): Language {
  if (typeof window === 'undefined') {
    return 'gr';
  }

  const stored = window.localStorage.getItem(LANGUAGE_STORAGE_KEY);
  if (stored === 'en' || stored === 'gr') {
    return stored;
  }

  return 'gr';
}

export function setLanguage(language: Language) {
  if (typeof window === 'undefined') {
    return;
  }
  window.localStorage.setItem(LANGUAGE_STORAGE_KEY, language);
}

export function getTranslation(key: TranslationKey, language: Language): string {
  const lang = translations[language] ?? translations.gr;
  return lang[key] ?? key;
}
