/**
 * FilterPanel - Advanced filter controls for dashboard
 *
 * Features:
 * - Multiple filter types (checkbox, select, date range, search)
 * - Collapsible sections
 * - Clear all functionality
 * - Active filter count badge
 */

import React, { useState } from 'react';
import { colors, spacing, borders } from '../../styles/tokens';
import { DataBadge } from './DataBadge';

interface FilterOption {
  id: string;
  label: string;
  count?: number;
}

interface FilterSection {
  id: string;
  label: string;
  type: 'checkbox' | 'radio' | 'search';
  options: FilterOption[];
  defaultExpanded?: boolean;
}

interface FilterPanelProps {
  sections: FilterSection[];
  activeFilters: Record<string, string[]>;
  onFilterChange: (sectionId: string, values: string[]) => void;
  onClearAll: () => void;
  className?: string;
}

export function FilterPanel({
  sections,
  activeFilters,
  onFilterChange,
  onClearAll,
  className = '',
}: FilterPanelProps) {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(
    new Set(sections.filter((s) => s.defaultExpanded !== false).map((s) => s.id))
  );

  const toggleSection = (sectionId: string) => {
    setExpandedSections((prev) => {
      const next = new Set(prev);
      if (next.has(sectionId)) {
        next.delete(sectionId);
      } else {
        next.add(sectionId);
      }
      return next;
    });
  };

  const activeFilterCount = Object.values(activeFilters).flat().length;

  return (
    <div
      className={`bg-slate-800/30 rounded-xl border border-slate-700 ${className}`}
      style={{ padding: spacing.scale[5] }}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-2">
          <h3 className="text-lg font-semibold" style={{ color: colors.text.primary }}>
            Filters
          </h3>
          {activeFilterCount > 0 && (
            <DataBadge label={activeFilterCount.toString()} variant="cyan" size="sm" />
          )}
        </div>
        {activeFilterCount > 0 && (
          <button
            onClick={onClearAll}
            className="text-sm font-medium hover:opacity-80 transition-opacity"
            style={{ color: colors.primary.cyan }}
          >
            Clear all
          </button>
        )}
      </div>

      {/* Filter Sections */}
      <div className="space-y-4">
        {sections.map((section) => {
          const isExpanded = expandedSections.has(section.id);
          const sectionFilters = activeFilters[section.id] || [];

          return (
            <div key={section.id} className="border-b border-slate-700 last:border-b-0 pb-4">
              {/* Section Header */}
              <button
                onClick={() => toggleSection(section.id)}
                className="w-full flex items-center justify-between py-2 hover:opacity-80 transition-opacity"
              >
                <span className="text-sm font-semibold" style={{ color: colors.text.secondary }}>
                  {section.label}
                  {sectionFilters.length > 0 && (
                    <span className="ml-2 text-xs" style={{ color: colors.primary.cyan }}>
                      ({sectionFilters.length})
                    </span>
                  )}
                </span>
                <span className="text-lg" style={{ color: colors.text.tertiary }}>
                  {isExpanded ? '−' : '+'}
                </span>
              </button>

              {/* Section Content */}
              {isExpanded && (
                <div className="mt-2 space-y-2">
                  {section.type === 'search' && (
                    <input
                      type="text"
                      placeholder={`Search ${section.label.toLowerCase()}...`}
                      className="w-full px-3 py-2 rounded-lg text-sm"
                      style={{
                        backgroundColor: colors.background.elevated,
                        border: `1px solid ${colors.neutral[700]}`,
                        color: colors.text.primary,
                      }}
                      onChange={(e) => {
                        const value = e.target.value.trim();
                        onFilterChange(section.id, value ? [value] : []);
                      }}
                    />
                  )}

                  {(section.type === 'checkbox' || section.type === 'radio') &&
                    section.options.map((option) => {
                      const isChecked = sectionFilters.includes(option.id);

                      return (
                        <label
                          key={option.id}
                          className="flex items-center gap-2 py-1.5 px-2 rounded-lg hover:bg-slate-700/50 cursor-pointer transition-colors"
                        >
                          <input
                            type={section.type}
                            checked={isChecked}
                            onChange={(e) => {
                              if (section.type === 'radio') {
                                onFilterChange(section.id, [option.id]);
                              } else {
                                const next = e.target.checked
                                  ? [...sectionFilters, option.id]
                                  : sectionFilters.filter((id) => id !== option.id);
                                onFilterChange(section.id, next);
                              }
                            }}
                            className="rounded"
                            style={{ accentColor: colors.primary.cyan }}
                          />
                          <span className="text-sm flex-1" style={{ color: colors.text.secondary }}>
                            {option.label}
                          </span>
                          {option.count !== undefined && (
                            <span className="text-xs" style={{ color: colors.text.tertiary }}>
                              {option.count}
                            </span>
                          )}
                        </label>
                      );
                    })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
