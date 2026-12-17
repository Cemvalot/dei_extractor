'use client';

import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { runTransform, runConsumptionsTransform, TransformOptions } from '@/lib/transformApi';
import { getTranslation, getCurrentLanguage, setLanguage } from '@/lib/i18n';
import { Language } from '@/lib/types';
import { FileText, BarChart3, Wand2, FileSpreadsheet, ArrowRight, Globe } from 'lucide-react';

export default function TransformPage() {
  const [currentLanguage, setCurrentLanguage] = useState<Language>('gr');
  const [activeTab, setActiveTab] = useState<'phase1' | 'consumptions'>('phase1');

  // Read the persisted language only after mount to avoid a server/client hydration mismatch
  useEffect(() => {
    setCurrentLanguage(getCurrentLanguage());
  }, []);

  const handleLanguageToggle = () => {
    const newLanguage: Language = currentLanguage === 'gr' ? 'en' : 'gr';
    setCurrentLanguage(newLanguage);
    setLanguage(newLanguage);
  };

  // Phase-1 transform state
  const [xlsx, setXlsx] = useState<File | null>(null);
  const [classMap, setClassMap] = useState<File | null>(null);
  const [year, setYear] = useState<number>(new Date().getFullYear() >= 2023 ? 2023 : new Date().getFullYear());
  const [keepStr, setKeepStr] = useState<boolean>(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Consumptions transform state
  const [dataFile, setDataFile] = useState<File | null>(null);
  const [consumptionsBusy, setConsumptionsBusy] = useState(false);
  const [consumptionsError, setConsumptionsError] = useState<string | null>(null);

  const onRun = async () => {
    setError(null);
    if (!xlsx) { setError('Please select a Phase-1 .xlsx file'); return; }
    setBusy(true);
    try {
      const { blob, filename } = await runTransform(xlsx, { year, keepStrIds: keepStr, classMapFile: classMap });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setError(e?.message || 'Transform failed');
    } finally {
      setBusy(false);
    }
  };

  const onRunConsumptions = async () => {
    setConsumptionsError(null);
    if (!dataFile) {
      setConsumptionsError(getTranslation('noDataFileSelected', currentLanguage));
      return;
    }
    setConsumptionsBusy(true);
    try {
      const { blob, filename } = await runConsumptionsTransform(dataFile);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setConsumptionsError(e?.message || getTranslation('transformError', currentLanguage));
    } finally {
      setConsumptionsBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation — bigger, more visible tab switcher, glass bar */}
      <header className="sticky top-0 z-50 border-b border-white/10 bg-black/60 backdrop-blur-2xl backdrop-saturate-150">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between gap-6">
            <span className="text-[15px] font-semibold tracking-[-0.16px] text-white">Transform workspace</span>
            <div className="flex items-center gap-5">
              <nav aria-label="Workspace" className="flex items-center gap-1 rounded-full border border-white/15 bg-white/10 p-1 backdrop-blur-xl">
                <a
                  href="/"
                  className="rounded-full px-4 py-1.5 text-[13px] font-medium tracking-[-0.13px] text-white/80 transition-colors hover:bg-white/10 hover:text-white"
                >
                  Extract
                </a>
                <a
                  href="/transform"
                  aria-current="page"
                  className="rounded-full bg-white px-4 py-1.5 text-[13px] font-medium tracking-[-0.13px] text-black"
                >
                  Transform
                </a>
              </nav>
              <button
                onClick={handleLanguageToggle}
                className="flex items-center space-x-1.5 text-[13px] font-normal tracking-[-0.13px] text-white/70 transition-colors hover:text-white"
                aria-label="Toggle language"
              >
                <Globe className="h-4 w-4" />
                <span>{getTranslation('languageSwitch', currentLanguage)}</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Hero — dark gradient with glass accents and a small transform visual */}
      <section className="relative overflow-hidden bg-gradient-to-br from-[#1a1a2e] via-[#16162a] to-black px-6 py-20 text-center">
        <div className="pointer-events-none absolute -top-24 left-1/2 h-72 w-[36rem] -translate-x-1/2 rounded-full bg-primary/25 blur-[100px]" />
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage: 'radial-gradient(rgba(255,255,255,0.6) 1px, transparent 1px)',
            backgroundSize: '28px 28px',
          }}
        />

        <div className="relative mx-auto mb-8 flex items-center justify-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/15 bg-white/10 backdrop-blur-xl shadow-[0_8px_24px_rgba(0,0,0,0.35)]">
            <FileSpreadsheet className="h-6 w-6 text-white/80" />
          </div>
          <ArrowRight className="h-4 w-4 text-white/30" />
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-primary/30 bg-primary/15 backdrop-blur-xl shadow-[0_8px_28px_rgba(0,113,227,0.35)]">
            <Wand2 className="h-7 w-7 text-primary" />
          </div>
          <ArrowRight className="h-4 w-4 text-white/30" />
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/15 bg-white/10 backdrop-blur-xl shadow-[0_8px_24px_rgba(0,0,0,0.35)]">
            <FileSpreadsheet className="h-6 w-6 text-white/80" />
          </div>
        </div>

        <div className="relative mx-auto max-w-2xl rounded-3xl border border-white/10 bg-white/5 px-8 py-10 backdrop-blur-2xl">
          <h1 className="text-[40px] font-semibold leading-[1.1] tracking-[-0.28px] text-white">Transform workspace</h1>
          <p className="mx-auto mt-3 max-w-xl text-[17px] font-normal leading-[1.47] tracking-[-0.374px] text-white/80">Phase-1 → Final dataset conversion</p>
        </div>
      </section>

      {/* Main Content */}
      <div className="bg-[#f5f5f7] px-6 py-16">
        <div className="mx-auto max-w-4xl space-y-6">
        {/* Tab Navigation */}
        <div className="flex space-x-1 rounded-lg bg-accent p-1">
          <button
            onClick={() => setActiveTab('phase1')}
            className={`flex items-center space-x-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'phase1'
                ? 'bg-card text-foreground'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            <FileText className="h-4 w-4" />
            <span>Phase-1 Transform</span>
          </button>
          <button
            onClick={() => setActiveTab('consumptions')}
            className={`flex items-center space-x-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'consumptions'
                ? 'bg-card text-foreground'
                : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            <BarChart3 className="h-4 w-4" />
            <span>{getTranslation('consumptionsTransform', currentLanguage)}</span>
          </button>
        </div>

        {/* Phase-1 Transform Tab */}
        {activeTab === 'phase1' && (
          <>
            <Card>
              <CardHeader>
                <CardTitle>Upload Files</CardTitle>
                <CardDescription>Phase-1 Excel is required. Classification CSV is optional.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="block text-sm font-medium">Phase-1 Excel (.xlsx)</label>
                  <input
                    type="file"
                    accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel"
                    onChange={(e) => setXlsx(e.target.files?.[0] || null)}
                    className="mt-1 block text-sm text-muted-foreground file:mr-3 file:rounded-full file:border-0 file:bg-secondary file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-secondary-foreground hover:file:bg-accent"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium">Classification CSV (optional)</label>
                  <input
                    type="file"
                    accept=".csv,text/csv"
                    onChange={(e) => setClassMap(e.target.files?.[0] || null)}
                    className="mt-1 block text-sm text-muted-foreground file:mr-3 file:rounded-full file:border-0 file:bg-secondary file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-secondary-foreground hover:file:bg-accent"
                  />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Options</CardTitle>
                <CardDescription>Choose year and output preferences.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-4">
                  <label className="w-32 text-sm font-medium">Year</label>
                  <input type="number" className="rounded-md border border-input bg-background px-2 py-1 w-40 text-foreground"
                    value={year} onChange={(e) => setYear(parseInt(e.target.value || '2023', 10))}/>
                </div>
                <div className="flex items-center gap-4">
                  <label className="w-32 text-sm font-medium">Keep string IDs</label>
                  <input type="checkbox" checked={keepStr} onChange={(e) => setKeepStr(e.target.checked)} />
                </div>
                {error && <p className="text-destructive text-sm">{error}</p>}
                <Button onClick={onRun} disabled={!xlsx || busy}>
                  {busy ? 'Processing…' : 'Run Transform'}
                </Button>
              </CardContent>
            </Card>
          </>
        )}

        {/* Consumptions Transform Tab */}
        {activeTab === 'consumptions' && (
          <>
            <Card>
              <CardHeader>
                <CardTitle>{getTranslation('consumptionsTransform', currentLanguage)}</CardTitle>
                <CardDescription>{getTranslation('consumptionsTransformDescription', currentLanguage)}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="block text-sm font-medium">{getTranslation('dataFileLabel', currentLanguage)}</label>
                  <input
                    type="file"
                    accept=".xlsx,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"
                    onChange={(e) => setDataFile(e.target.files?.[0] || null)}
                    className="mt-1 block text-sm text-muted-foreground file:mr-3 file:rounded-full file:border-0 file:bg-secondary file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-secondary-foreground hover:file:bg-accent"
                  />
                  <p className="text-sm text-muted-foreground mt-1">
                    {getTranslation('dataFileAccepted', currentLanguage)}
                  </p>
                </div>
                {consumptionsError && <p className="text-destructive text-sm">{consumptionsError}</p>}
                <Button onClick={onRunConsumptions} disabled={!dataFile || consumptionsBusy}>
                  {consumptionsBusy ? getTranslation('transformProcessing', currentLanguage) : getTranslation('transformButton', currentLanguage)}
                </Button>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Grouping Logic</CardTitle>
                <CardDescription>How data is grouped by consumption period and measurements are displayed</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="p-4 bg-muted rounded-lg">
                    <h4 className="font-medium mb-2">Data Organization:</h4>
                    <p className="text-sm text-muted-foreground">
                      <strong>Group by: ΠερίοδοςΚατανάλωσης_Αρχή</strong>
                    </p>
                    <p className="text-sm text-muted-foreground mt-2">
                      For each consumption period, show all accounts with their measurements
                    </p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 border border-border rounded-lg">
                      <h4 className="font-medium text-primary mb-2">Per Account</h4>
                      <p className="text-sm text-muted-foreground mb-2">Shows for each account:</p>
                      <ul className="text-sm space-y-1">
                        <li>• Προηγούμενη_Μέτρηση</li>
                        <li>• Τελευταία_Μέτρηση</li>
                        <li>• Συνολική_Κατανάλωση</li>
                        <li>• Account details & dates</li>
                      </ul>
                    </div>

                    <div className="p-4 border border-border rounded-lg">
                      <h4 className="font-medium text-foreground mb-2">Period Summary</h4>
                      <p className="text-sm text-muted-foreground mb-2">Shows totals for each period:</p>
                      <ul className="text-sm space-y-1">
                        <li>• Total accounts count</li>
                        <li>• Sum of all measurements</li>
                        <li>• Period start/end dates</li>
                        <li>• Highlighted summary row</li>
                      </ul>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </>
        )}
        </div>
      </div>
    </div>
  );
}
