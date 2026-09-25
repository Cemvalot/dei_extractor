'use client';

import React, { useState, useEffect } from 'react';
import { UploadZone } from '@/components/UploadZone';
import { OptionsForm } from '@/components/OptionsForm';
import { ProcessPanel } from '@/components/ProcessPanel';
import { HistoryList } from '@/components/HistoryList';
import { useExtractorStore } from '@/store/useExtractorStore';
import { getTranslation, getCurrentLanguage, setLanguage } from '@/lib/i18n';
import { Language } from '@/lib/types';
import { Globe, FileText, Sparkles, FileSpreadsheet, ArrowRight } from 'lucide-react';

export default function HomePage() {
  const { setLanguage: setStoreLanguage } = useExtractorStore();
  const [currentLanguage, setCurrentLanguage] = useState<Language>('gr');
  const [isClient, setIsClient] = useState(false);

  // Initialize language from localStorage
  useEffect(() => {
    setIsClient(true);
    const savedLanguage = getCurrentLanguage();
    setCurrentLanguage(savedLanguage);
    setStoreLanguage(savedLanguage);
  }, [setStoreLanguage]);

  const handleLanguageToggle = () => {
    const newLanguage: Language = currentLanguage === 'gr' ? 'en' : 'gr';
    setCurrentLanguage(newLanguage);
    setLanguage(newLanguage);
    setStoreLanguage(newLanguage);
  };

  // Prevent hydration mismatch by using consistent initial state
  const displayLanguage = isClient ? currentLanguage : 'gr';

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation — bigger, more visible tab switcher, glass bar */}
      <header className="sticky top-0 z-50 border-b border-white/10 bg-black/60 backdrop-blur-2xl backdrop-saturate-150">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between gap-6">
            <span className="text-[15px] font-semibold tracking-[-0.16px] text-white">
              {getTranslation('appName', displayLanguage)}
            </span>
            <div className="flex items-center gap-5">
              <nav aria-label="Workspace" className="flex items-center gap-1 rounded-full border border-white/15 bg-white/10 p-1 backdrop-blur-xl">
                <a
                  href="/"
                  aria-current="page"
                  className="rounded-full bg-white px-4 py-1.5 text-[13px] font-medium tracking-[-0.13px] text-black"
                >
                  Extract
                </a>
                <a
                  href="/transform"
                  className="rounded-full px-4 py-1.5 text-[13px] font-medium tracking-[-0.13px] text-white/80 transition-colors hover:bg-white/10 hover:text-white"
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
                <span>{getTranslation('languageSwitch', displayLanguage)}</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Hero — dark gradient with glass accents and a small PDF-to-data visual */}
      <section className="relative overflow-hidden bg-gradient-to-br from-[#1a1a2e] via-[#16162a] to-black px-6 py-20 text-center">
        <div className="pointer-events-none absolute -top-24 left-1/2 h-72 w-[36rem] -translate-x-1/2 rounded-full bg-primary/25 blur-[100px]" />
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage: 'radial-gradient(rgba(255,255,255,0.6) 1px, transparent 1px)',
            backgroundSize: '28px 28px',
          }}
        />

        {/* Floating PDF → data glyph row */}
        <div className="relative mx-auto mb-8 flex items-center justify-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/15 bg-white/10 backdrop-blur-xl shadow-[0_8px_24px_rgba(0,0,0,0.35)]">
            <FileText className="h-6 w-6 text-white/80" />
          </div>
          <ArrowRight className="h-4 w-4 text-white/30" />
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-primary/30 bg-primary/15 backdrop-blur-xl shadow-[0_8px_28px_rgba(0,113,227,0.35)]">
            <Sparkles className="h-7 w-7 text-primary" />
          </div>
          <ArrowRight className="h-4 w-4 text-white/30" />
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/15 bg-white/10 backdrop-blur-xl shadow-[0_8px_24px_rgba(0,0,0,0.35)]">
            <FileSpreadsheet className="h-6 w-6 text-white/80" />
          </div>
        </div>

        <div className="relative mx-auto max-w-2xl rounded-3xl border border-white/10 bg-white/5 px-8 py-10 backdrop-blur-2xl">
          <h1 className="text-[40px] font-semibold leading-[1.1] tracking-[-0.28px] text-white">
            {getTranslation('appName', displayLanguage)}
          </h1>
          <p className="mx-auto mt-3 max-w-xl text-[17px] font-normal leading-[1.47] tracking-[-0.374px] text-white/80">
            {getTranslation('appSubtitle', displayLanguage)}
          </p>
        </div>
      </section>

      {/* Main Content */}
      <main className="bg-[#f5f5f7] px-6 py-16">
        <div className="mx-auto max-w-5xl space-y-14">
          <div className="text-center">
            <h2 className="text-[28px] font-normal leading-[1.14] tracking-[0.196px] text-foreground">Extraction workspace</h2>
            <p className="mt-2 text-[17px] leading-[1.47] tracking-[-0.374px] text-muted-foreground">
              Add your DEI bill PDFs, choose extraction settings, then run the job.
            </p>
          </div>

          {/* Step 1 + Step 2 side by side */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1.4fr_1fr]">
            <div className="space-y-3">
              <h3 className="text-[14px] font-semibold tracking-[-0.224px] text-muted-foreground">1. Add documents</h3>
              <UploadZone />
            </div>
            <div className="space-y-3">
              <h3 className="text-[14px] font-semibold tracking-[-0.224px] text-muted-foreground">2. Configure extraction</h3>
              <OptionsForm />
            </div>
          </div>

          {/* Step 3: Process */}
          <div className="space-y-3">
            <h3 className="text-[14px] font-semibold tracking-[-0.224px] text-muted-foreground">3. Process and download</h3>
            <ProcessPanel />
          </div>

          {/* Recent runs */}
          <div className="space-y-3">
            <h3 className="text-[14px] font-semibold tracking-[-0.224px] text-muted-foreground">Recent runs</h3>
            <HistoryList />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-[#f5f5f7] px-6 py-8">
        <div className="mx-auto max-w-5xl text-center">
          <p className="text-[12px] tracking-[-0.12px] text-muted-foreground">
            {getTranslation('privacyNote', displayLanguage)}
          </p>
        </div>
      </footer>
    </div>
  );
}
