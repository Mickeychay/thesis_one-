import React from 'react';

/**
 * Simple test component to verify Visualization tab is working
 */
export default function VisualizationDashboardTest() {
  return (
    <div className="min-h-screen bg-slate-950 text-white p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold mb-4">🎯 Visualization Dashboard Test</h1>
        <p className="text-lg mb-4">
          ถ้าคุณเห็นข้อความนี้ แสดงว่า Visualization tab ทำงานได้แล้ว!
        </p>

        <div className="bg-slate-800 rounded-lg p-6 mt-8">
          <h2 className="text-xl font-semibold mb-3">✅ การทดสอบ</h2>
          <ul className="space-y-2 text-slate-300">
            <li>✓ Component ถูก import สำเร็จ</li>
            <li>✓ React render ทำงาน</li>
            <li>✓ Tailwind CSS ทำงาน</li>
            <li>✓ Navigation ไป Visualization tab สำเร็จ</li>
          </ul>
        </div>

        <div className="bg-amber-900/30 border border-amber-600 rounded-lg p-6 mt-8">
          <h2 className="text-xl font-semibold mb-3 text-amber-400">⚠️ ปัญหาที่อาจเกิดขึ้น</h2>
          <ol className="space-y-2 text-slate-300 list-decimal list-inside">
            <li>Visualization components (H2LParameterSimulator, RetrievalMetricsSmallMultiples, ClinicalRetrievalHeatmap) อาจมี error</li>
            <li>Dependencies ขาดหาย (Recharts, D3, Three.js)</li>
            <li>Browser console มี JavaScript error</li>
          </ol>
        </div>

        <div className="bg-teal-900/30 border border-teal-600 rounded-lg p-6 mt-8">
          <h2 className="text-xl font-semibold mb-3 text-teal-400">🔍 ขั้นตอนถัดไป</h2>
          <ol className="space-y-2 text-slate-300 list-decimal list-inside">
            <li>เปิด Browser Console (F12) และดู error messages</li>
            <li>ตรวจสอบว่า npm dependencies ติดตั้งครบหรือไม่</li>
            <li>ถ้ายังไม่เห็น แสดงว่ามีปัญหาที่ routing หรือ activeTab state</li>
          </ol>
        </div>
      </div>
    </div>
  );
}
