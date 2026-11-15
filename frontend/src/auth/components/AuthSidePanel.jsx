const HIGHLIGHTS = [
  {
    icon: 'clinical_notes',
    title: 'เริ่มจากเรื่องราวของผู้รับบริการ',
    description: 'ป้อนข้อความเคสและดูประเด็นที่ระบบตรวจพบ พร้อมข้อความต้นทางสำหรับทบทวน',
  },
  {
    icon: 'rule',
    title: 'ตรวจเหตุผลและบริบท',
    description: 'ติดตามคำปฏิเสธ บริบทบุคคล และเส้นทางการประมวลผลในพื้นที่อธิบายผล',
  },
  {
    icon: 'query_stats',
    title: 'อ่านผลเทียบกับหลักฐาน',
    description: 'สำรวจผลประเมินและเปรียบเทียบวิธีค้นคืนจากข้อมูลที่บันทึกไว้ พร้อมแหล่งที่มา',
  },
];

export function AuthSidePanel() {
  return (
    <div className="space-y-9">
      <div>
        <span className="text-xs font-semibold uppercase tracking-[0.2em] text-teal-300">CLINICAL RESEARCH WORKSPACE</span>
        <h1 className="mt-5 max-w-lg font-headline text-4xl font-semibold leading-[1.4] text-white xl:text-5xl">
          เห็นบริบทชัด<br />ทบทวนอย่างมีหลักฐาน
        </h1>
        <p className="mt-4 text-base leading-relaxed text-teal-100/85">
          พื้นที่เดียวสำหรับทบทวนเคส เข้าใจเหตุผลของระบบ<br className="hidden xl:block" /> และสำรวจหลักฐานการค้นคืนด้วย H2L
        </p>
      </div>

      <ul className="space-y-5">
        {HIGHLIGHTS.map((item, index) => (
          <li key={item.title} className="flex gap-4">
            <span aria-hidden="true" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/5 text-xs font-semibold text-teal-200">
              0{index + 1}
            </span>
            <div>
              <p className="font-headline text-base font-semibold text-white">{item.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-teal-100/75">{item.description}</p>
            </div>
          </li>
        ))}
      </ul>

    </div>
  );
}
