/**
 * ExportMenu - Export functionality for charts and data
 *
 * Features:
 * - Export to CSV, PNG, PDF, JSON
 * - Custom filename support
 * - Loading states
 * - Dropdown menu UI
 * - Real export implementations
 */

import React, { useState } from 'react';
import { colors, shadows } from '../../styles/tokens';
import { exportToCSV, exportToJSON, exportToPNG, exportToPDF } from '../../utils/exportUtils';

interface ExportOption {
  id: string;
  label: string;
  icon: string;
  format: 'csv' | 'png' | 'pdf' | 'json';
}

interface ExportMenuProps {
  data?: any;
  filename?: string;
  onExport?: (format: string, filename: string) => Promise<void>;
  options?: ExportOption[];
  className?: string;
  elementToCapture?: HTMLElement | null;
}

const defaultOptions: ExportOption[] = [
  { id: 'csv', label: 'Export as CSV', icon: '📊', format: 'csv' },
  { id: 'png', label: 'Export as PNG', icon: '🖼️', format: 'png' },
  { id: 'pdf', label: 'Export as PDF', icon: '📄', format: 'pdf' },
  { id: 'json', label: 'Export as JSON', icon: '{ }', format: 'json' },
];

export function ExportMenu({
  data,
  filename = 'export',
  onExport,
  options = defaultOptions,
  className = '',
  elementToCapture = null,
}: ExportMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [exportStatus, setExportStatus] = useState<string | null>(null);

  /**
   * Handle export based on format
   */
  const handleExport = async (format: string) => {
    if (onExport) {
      // Use custom export handler if provided
      try {
        setLoading(true);
        await onExport(format, filename);
        setExportStatus('success');
        setTimeout(() => {
          setIsOpen(false);
          setExportStatus(null);
        }, 1500);
      } catch (error) {
        console.error('Export failed:', error);
        setExportStatus('error');
        setTimeout(() => setExportStatus(null), 3000);
      } finally {
        setLoading(false);
      }
      return;
    }

    // Default export implementations
    try {
      setLoading(true);
      setExportStatus('exporting');

      let success = false;
      switch (format) {
        case 'csv':
          if (!data) throw new Error('No data to export');
          success = exportToCSV(data, filename);
          break;
        case 'png':
          success = await exportToPNG(
            elementToCapture || document.querySelector('main'),
            filename
          );
          break;
        case 'pdf':
          success = await exportToPDF(
            elementToCapture || document.querySelector('main'),
            filename
          );
          break;
        case 'json':
          if (!data) throw new Error('No data to export');
          success = exportToJSON(data, filename);
          break;
        default:
          throw new Error(`Unsupported format: ${format}`);
      }

      if (success) {
        setExportStatus('success');
        setTimeout(() => {
          setIsOpen(false);
          setExportStatus(null);
        }, 1500);
      }
    } catch (error) {
      console.error('Export failed:', error);
      setExportStatus('error');
      setTimeout(() => setExportStatus(null), 3000);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={`relative ${className}`}>
      {/* Trigger Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        disabled={loading}
        className="px-4 py-2 rounded-lg font-medium text-sm transition-all hover:opacity-90 disabled:opacity-50"
        style={{
          backgroundColor: colors.background.elevated,
          color: colors.text.secondary,
          border: `1px solid ${colors.neutral[700]}`,
        }}
      >
        <span className="inline-flex items-center gap-2">
          <span>📥</span>
          {loading ? 'Exporting...' : exportStatus === 'success' ? '✓ Done!' : 'Export'}
          {!loading && exportStatus !== 'success' && <span className="text-xs">▼</span>}
        </span>
      </button>

      {/* Dropdown Menu */}
      {isOpen && !loading && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 z-40"
            onClick={() => setIsOpen(false)}
          />

          {/* Menu */}
          <div
            className="absolute right-0 mt-2 w-56 rounded-lg z-50 overflow-hidden"
            style={{
              backgroundColor: colors.background.elevated,
              border: `1px solid ${colors.neutral[700]}`,
              boxShadow: shadows.xl,
            }}
          >
            <div className="py-1">
              {options.map((option) => (
                <button
                  key={option.id}
                  onClick={() => handleExport(option.format)}
                  className="w-full px-4 py-2.5 text-left text-sm transition-colors hover:bg-slate-700/50"
                  style={{ color: colors.text.secondary }}
                >
                  <span className="inline-flex items-center gap-3">
                    <span className="text-lg">{option.icon}</span>
                    <span>{option.label}</span>
                  </span>
                </button>
              ))}
            </div>

            {/* Footer */}
            <div
              className="px-4 py-2 text-xs border-t"
              style={{
                color: colors.text.tertiary,
                borderColor: colors.neutral[700],
              }}
            >
              Filename: <span className="font-mono text-xs">{filename}</span>
            </div>

            {/* Status Message */}
            {exportStatus === 'error' && (
              <div
                className="px-4 py-2 text-xs border-t"
                style={{
                  color: colors.semantic.error,
                  backgroundColor: 'rgba(239, 68, 68, 0.1)',
                  borderColor: colors.neutral[700],
                }}
              >
                ❌ Export failed. Check console for details.
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
