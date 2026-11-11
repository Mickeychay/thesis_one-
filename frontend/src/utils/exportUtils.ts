/**
 * Export Utilities - Helper functions for exporting data and visualizations
 *
 * Provides functions for:
 * - CSV conversion and download
 * - PNG screenshot capture
 * - PDF generation
 * - JSON export
 */

/**
 * Convert data to CSV format and download
 */
export function exportToCSV(data: any, filename: string): boolean {
  try {
    let csvContent = '';

    if (Array.isArray(data)) {
      // Array of objects - create CSV with headers
      if (data.length > 0 && typeof data[0] === 'object') {
        const headers = Object.keys(data[0]);
        csvContent = headers.join(',') + '\n';

        data.forEach((row) => {
          const values = headers.map((header) => {
            const value = row[header];
            // Escape commas and quotes
            if (typeof value === 'string' && (value.includes(',') || value.includes('"'))) {
              return `"${value.replace(/"/g, '""')}"`;
            }
            return value ?? '';
          });
          csvContent += values.join(',') + '\n';
        });
      }
    } else if (typeof data === 'object' && data !== null) {
      // Object - convert to key-value pairs
      csvContent = 'Key,Value\n';
      Object.entries(data).forEach(([key, value]) => {
        const escapedValue = typeof value === 'string' && value.includes(',')
          ? `"${value}"`
          : value;
        csvContent += `${key},${escapedValue}\n`;
      });
    } else {
      throw new Error('Unsupported data format for CSV export');
    }

    // Create blob and download
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    downloadBlob(blob, `${filename}.csv`);

    return true;
  } catch (error) {
    console.error('CSV export failed:', error);
    throw error;
  }
}

/**
 * Export to JSON format
 */
export function exportToJSON(data: any, filename: string): boolean {
  try {
    const jsonString = JSON.stringify(data, null, 2);
    const blob = new Blob([jsonString], { type: 'application/json' });
    downloadBlob(blob, `${filename}.json`);
    return true;
  } catch (error) {
    console.error('JSON export failed:', error);
    throw error;
  }
}

/**
 * Helper to download blob as file
 */
function downloadBlob(blob: Blob, filename: string) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(link.href);
}

/**
 * Capture element as PNG using html2canvas
 */
export async function exportToPNG(
  element: HTMLElement | null,
  filename: string,
  backgroundColor = '#0F172A'
): Promise<boolean> {
  try {
    if (!element) throw new Error('No element to capture');

    // Dynamic import to reduce bundle size
    const html2canvas = (await import('html2canvas')).default;

    const canvas = await html2canvas(element, {
      backgroundColor,
      scale: 2, // High DPI for better quality
      logging: false,
      useCORS: true,
    });

    return new Promise((resolve, reject) => {
      canvas.toBlob((blob) => {
        if (!blob) {
          reject(new Error('Failed to create blob'));
          return;
        }
        downloadBlob(blob, `${filename}.png`);
        resolve(true);
      });
    });
  } catch (error) {
    console.error('PNG export failed:', error);
    throw error;
  }
}

/**
 * Export element as PDF using jsPDF
 */
export async function exportToPDF(
  element: HTMLElement | null,
  filename: string,
  backgroundColor = '#0F172A'
): Promise<boolean> {
  try {
    if (!element) throw new Error('No element to capture');

    // Dynamic imports
    const [{ jsPDF }, html2canvas] = await Promise.all([
      import('jspdf'),
      import('html2canvas').then(m => m.default),
    ]);

    const canvas = await html2canvas(element, {
      backgroundColor,
      scale: 2,
      logging: false,
      useCORS: true,
    });

    const imgData = canvas.toDataURL('image/png');
    const imgWidth = canvas.width;
    const imgHeight = canvas.height;

    // Create PDF with appropriate orientation
    const pdf = new jsPDF({
      orientation: imgWidth > imgHeight ? 'landscape' : 'portrait',
      unit: 'px',
      format: [imgWidth, imgHeight],
    });

    pdf.addImage(imgData, 'PNG', 0, 0, imgWidth, imgHeight);
    pdf.save(`${filename}.pdf`);

    return true;
  } catch (error) {
    console.error('PDF export failed:', error);
    throw error;
  }
}
