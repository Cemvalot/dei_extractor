'use client';

import React, { useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { useExtractorStore } from '@/store/useExtractorStore';
import { getTranslation, getCurrentLanguage } from '@/lib/i18n';
import { Language } from '@/lib/types';
import { downloadZip, ApiError } from '@/lib/api';
import { Download, Calendar, Settings, FileText } from 'lucide-react';

export function HistoryList() {
  const { history, errorRun } = useExtractorStore();
  const [language, setLanguage] = useState<Language>('gr');

  // Read the persisted language only after mount to avoid a server/client hydration mismatch
  useEffect(() => {
    setLanguage(getCurrentLanguage());
  }, []);

  const handleDownload = async (runId: string) => {
    try {
      await downloadZip(runId);
    } catch (error) {
      console.error('Download Error:', error);
      if (error instanceof ApiError) {
        errorRun(error.message);
      } else {
        errorRun(getTranslation('errorUnknown', language));
      }
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString(language === 'gr' ? 'el-GR' : 'en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const getOptionsSummary = (options: any) => {
    const parts = [];
    if (options.apply_filter) {
      parts.push(language === 'gr' ? 'Φίλτρο' : 'Filter');
    }
    if (options.verbose) {
      parts.push(language === 'gr' ? 'Λεπτομερή' : 'Verbose');
    }
    parts.push(options.language === 'gr' ? 'Ελληνικά' : 'English');
    return parts.join(' • ');
  };

  if (history.length === 0) {
    return (
      <Card>
        <CardContent className="py-10 text-center">
          <FileText className="mx-auto mb-3 h-8 w-8 text-muted-foreground/50" />
          <p className="text-sm text-muted-foreground">
            {getTranslation('historyEmpty', language)}
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent className="p-2">
        <div className="divide-y">
          {history.map((item, index) => (
            <div
              key={`${item.run_id}-${item.createdAt}-${index}`}
              className="flex items-center justify-between gap-4 p-3"
            >
              <div className="flex min-w-0 flex-1 items-center space-x-3">
                <FileText className="h-4 w-4 flex-shrink-0 text-muted-foreground" />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center space-x-2 text-sm">
                    <Calendar className="h-3 w-3 text-muted-foreground" />
                    <span className="font-medium">
                      {formatDate(item.createdAt)}
                    </span>
                  </div>
                  <div className="mt-1 flex items-center space-x-2 text-xs text-muted-foreground">
                    <Settings className="h-3 w-3" />
                    <span>{getOptionsSummary(item.options)}</span>
                  </div>
                  <div className="mt-1 font-mono text-xs text-muted-foreground">
                    ID: {item.run_id}
                  </div>
                </div>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleDownload(item.run_id)}
                className="flex-shrink-0"
              >
                <Download className="h-3 w-3 mr-1" />
                {getTranslation('historyDownload', language)}
              </Button>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
