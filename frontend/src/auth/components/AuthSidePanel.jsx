const HIGHLIGHTS = [
  {
    icon: 'auto_awesome',
    title: 'H2L Scoring แบบเรียลไทม์',
    description: 'ติดตามสมการ S_final = S_rerank × exp(α_eff × mean(w·Φ)) × P(rel|profile) พร้อมแผนที่หลักฐานเชิงความหมาย',
  },
  {
    icon: 'rule',
    title: 'กฎบริบทและ Negation Gate',
    description: 'กรองคำปฏิเสธ อดีต และบริบทที่ไม่ใช่ผู้รับบริการด้วย L1 + L2 โดยไม่บวก false positive',
  },
  {
    icon: 'clinical_notes',
    title: 'แผนการช่วยเหลือและสหวิชาชีพ',
    description: 'ส่งออกแผนระยะสั้น/ระยะยาว พร้อม JSON สำหรับ HIS ตามกรอบสังคมสงเคราะห์ทางคลินิก',
  },
];

export function AuthSidePanel() {
  return (
    <div className="space-y-10">
      <div>
        <span className="inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-400/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-teal-200">
          <span aria-hidden="true" className="material-symbols-outlined text-[14px]">verified</span>
          สำหรับงานสังคมสงเคราะห์คลินิก
        </span>
        <h1 className="mt-5 font-headline text-3xl font-bold leading-tight text-white xl:text-4xl">
          เข้าถึงการวิเคราะห์เคสด้วย H2L<br />แบบโปร่งใสและตรวจสอบได้
        </h1>
        <p className="mt-4 text-base leading-relaxed text-teal-100/85">
          แดชบอร์ดนี้ออกแบบมาเพื่อนักสังคมสงเคราะห์และผู้ควบคุมงาน
          เพื่อทบทวนผลการประเมิน เหตุผลเชิงลึก และหลักฐานสนับสนุนทุกรายการก่อนส่งต่อผู้เชี่ยวชาญ
        </p>
      </div>

      <ul className="space-y-5">
        {HIGHLIGHTS.map((item) => (
          <li key={item.title} className="flex gap-4">
            <span aria-hidden="true" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-white/8 backdrop-blur">
              <span className="material-symbols-outlined text-[22px] text-teal-300">{item.icon}</span>
            </span>
            <div>
              <p className="font-headline text-base font-semibold text-white">{item.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-teal-100/75">{item.description}</p>
            </div>
          </li>
        ))}
      </ul>

      <div className="grid grid-cols-3 gap-3 rounded-xl border border-white/10 bg-white/5 p-4 backdrop-blur">
        <Stat label="เคสที่ผ่านการประเมิน" value="2,148" tone="text-teal-200" />
        <Stat label="ความแม่นยำเฉลี่ย" value="0.91" tone="text-emerald-300" />
        <Stat label="หน่วยงานที่ใช้งาน" value="38" tone="text-sky-300" />
      </div>
    </div>
  );
}

function Stat({ label, value, tone }) {
  return (
    <div className="text-center">
      <div className={`font-headline text-2xl font-bold ${tone}`}>{value}</div>
      <div className="mt-1 text-[11px] uppercase tracking-wider text-teal-100/70">{label}</div>
    </div>
  );
}
