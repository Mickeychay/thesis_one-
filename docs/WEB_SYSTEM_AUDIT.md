# ผลตรวจระบบเว็บ H2L

วันที่ตรวจ: 15 พฤศจิกายน 2026 (Asia/Bangkok)

## ขอบเขตและวิธีอ่านผล

ตรวจ React UI ใน `frontend/` ที่เรียก FastAPI ใน `api/main.py` โดยแยกหลักฐานสามระดับ:

1. **Unit / contract tests** ตรวจตรรกะและสัญญาข้อมูล รวมถึงกรณีที่ใช้ test doubles จึงไม่ใช่ผลรันโมเดลจริง
2. **Browser checks** ตรวจการทำงานใน Chrome จริง การเปลี่ยน state, navigation, keyboard และหน้าจอที่ render
3. **Live runtime** ต้องอ้างผลรัน API และโมเดลจริงแยกต่างหาก ห้ามนำการกดเลือก 32 แบบใน UI ไปอ้างว่า inference จริงครบ 32 แบบ

คำว่า “ผ่าน” ในเอกสารนี้ใช้กับกรณีที่ระบุเท่านั้น ไม่ใช่การรับรองทุกข้อความเคส ทุก environment หรือบริการภายนอก

## เส้นทางใช้งานหลัก

| ส่วนใช้งาน | การเชื่อมต่อ / สถานะ |
| --- | --- |
| เตรียมและวิเคราะห์เคส | `POST /analyze` ส่งข้อความ, strategy, L2 flag, model, Top-K และ user-adjusted spans |
| ตรวจความพร้อม | `GET /health`, `/runtime/status`, `/thesis/status` |
| ผลวิจัย | `GET /evaluation-summary` |
| ข้อมูล Visualize | `GET /evaluation/artifacts` ผ่าน `services/evaluationData.js` |
| จัดเตรียม audit | `POST /audit/prepare` อ้าง `case_id` ที่วิเคราะห์แล้ว |
| ส่งให้ผู้เชี่ยวชาญทบทวน | `POST /case/finalize` พร้อมสถานะราย finding, reviewer note และ override |
| ตำแหน่งคำสำคัญ | เลือกช่วงข้อความแล้วส่ง offsets จริงใน `user_adjusted_spans`; การเปลี่ยนข้อความล้างตำแหน่งเดิม |
| HIS JSON | แสดงและคัดลอก JSON สำหรับเตรียมส่งต่อ ยังไม่ใช่การเชื่อมต่อ HIS / EHR จริง |
| CSV / HTML export | ดาวน์โหลดค่าประเมินที่บันทึกไว้และ dashboard HTML ตามปุ่มที่ปรากฏ |
| `/viz`, `/visualize` | `GET` เปลี่ยนเส้นทาง 307 ไป `/#/visualizations` เพื่อไม่เปิด prototype เก่าที่ใช้คนละแหล่งข้อมูล |
| เข้าสู่ระบบ / สมัคร / OTP / SSO / recovery | **ระบบสาธิตภายในเบราว์เซอร์** ใช้ `auth/mockAuthApi.js` ไม่มีการเรียกผู้ให้บริการ OAuth/อีเมลจริง |

ไม่มี UI อัปโหลดเอกสารหรือประวัติรายการเคสถาวรในเส้นทางหลักที่ตรวจ จึงไม่อ้างว่าได้ทดสอบหรือมีสองฟังก์ชันนี้

## กลยุทธ์และจำนวนหลักฐาน

ตรวจกลุ่มทั้งสี่และคู่ Baseline / H2L ดังนี้:

| กลุ่ม | Baseline | H2L |
| --- | --- | --- |
| BM25 | `bm25_only` | `h2l-bm25` |
| Dense | `naive_rag` | `h2l-naive_rag` |
| HyDE | `hyde` | `h2l-hyde` |
| Hybrid | `basic` | `h2l-hybrid` |

ทุกกลยุทธ์เลือก Top-K 5, 10, 15 และ 20 ได้ใน Chrome จริง รวม 32 combinations. ใน Baseline ปุ่ม L2 แสดง off และ disabled; H2L เปิด L2 ได้ ผลนี้เป็น **UI selection coverage** ไม่ได้กดรัน inference ครบ 32 ครั้งจาก browser script

Backend contract matrix อยู่ใน `tests/test_api_strategy_contract.py` และตรวจว่าฝั่ง Baseline ปิด L2 จริงแม้ request ส่ง `enable_l2=true` โดย backend ใช้ policy ตาม strategy. หลักฐาน live runtime matrix ให้ดูไฟล์รายงาน runtime ที่ทีมตรวจ API สร้างแยกจาก browser selection report

## ข้อบกพร่องที่แก้

| ปัญหาที่ตรวจพบ | การแก้และหลักฐาน |
| --- | --- |
| ปุ่มแสดงรหัสผ่าน login/register เปลี่ยน icon แต่ input ยังเป็น password | `PasswordInput` รองรับชนิด input; ทั้งสองหน้าส่ง state จริง ตรวจผ่านใน Chrome |
| “จดจำ 30 วัน” แต่ session หมดอายุใน 30 ชั่วโมง | แก้ TTL เป็น 30 × 24 ชั่วโมง พร้อม unit test; กรณีไม่จดจำยัง 8 ชั่วโมง |
| รายการเข้าสู่ระบบล่าสุดแสดงเวลาก่อน login ปัจจุบัน | บันทึก `lastLoginAt` เดียวกันทั้ง session user และ local user store |
| ลิงก์ logo / terms / privacy ไม่ทำงาน เพราะ `preventDefault()` แล้วตรวจ `defaultPrevented` ทันที | ลิงก์กลับหน้าแรกใช้ native navigation; terms/privacy/help เปิด dialog พร้อม Escape, focus restore และ focus trap |
| ข้อความ OTP/SSO/recovery ทำให้เข้าใจว่าติดต่อบริการจริง | เพิ่มป้าย local demonstration และเปลี่ยน copy ทุกหน้าที่เกี่ยวข้องให้ตรงกับการจำลองจริง |
| อีเมล support ตัวอย่างและรายการเมนู “เร็วๆ นี้” | แทนด้วยคู่มือในเว็บและข้อมูลขอบเขตของบัญชีสาธิต |
| smoke script เดิมเข้าไม่ได้จาก browser ใหม่ | เพิ่มขั้นตอน login ด้วยบัญชี Demo เมื่อพบหน้าล็อกอิน |
| smoke script เดิมคาด Top-K เป็น input แต่ UI ใช้ native buttons | อ่านและเลือก `aria-pressed` ของปุ่ม `Top 5/10/15/20` ตาม UI จริง |
| smoke script เดิมรวมชื่อ icon ที่ซ่อนจาก accessibility และนับ filtered-out เป็นรายการที่ต้องทบทวน | อ่านข้อความ control โดยตัด `aria-hidden`; ระบุเฉพาะ finding cards ที่อยู่ในผลสรุป จึงตรวจ review payload ได้ตรงจำนวนจริง |
| ช่อง OTP หกช่องกำหนดความกว้างคงที่จนล้นหน้าจอ 320px | ให้แต่ละช่องยืดหดใน flex row โดยยังคงขนาดสูงสุด 48px; ตรวจ register/reset/OTP ที่ 320px ใน auth browser audit |
| หน้าสมัครบัญชีสาธิตอ้างว่าหน่วยงานจะตรวจข้อมูลภายในหนึ่งวัน | ระบุว่าบัญชีสร้างได้ทันทีในเบราว์เซอร์และไม่มีการส่งข้อมูลให้หน่วยงานตรวจสอบ |

## หลักฐาน browser ที่บันทึก

คำสั่งจาก `frontend/`:

```sh
H2L_DASHBOARD_URL=http://127.0.0.1:8000/ node scripts/audit-web-system.mjs
```

ค่าเริ่มต้นของ script และรอบยืนยันล่าสุด: `H2L_DASHBOARD_URL=http://127.0.0.1:8000/`, `CHROME_CDP_URL=http://127.0.0.1:9223`. รอบนี้ตรวจ frontend ที่ build แล้วซึ่ง FastAPI ให้บริการ. Script สร้าง tab ของตัวเองและใช้ browser profile สาธิตสำหรับ QA ไม่แตะ tab ที่ผู้ใช้กำลังทำงาน

ผลที่ตรวจผ่านล่าสุด: **89 checks**, **32 strategy/Top-K selections**, **24 route/viewport combinations**, **0 uncaught browser exceptions**

- ป้ายระบุบัญชีสาธิตและ fresh sign-in
- แสดง/ซ่อนรหัสผ่าน login และแสดงรหัสผ่าน registration
- terms dialog และการปิดด้วย Escape
- L2 control policy ในทั้ง 8 strategies
- Top-K ทั้ง 4 ค่าของแต่ละ strategy
- navigation พร้อม active workspace ครบ language/pipeline/vectors/research/visualizations/case
- login mobile width 390px และ mobile drawer ที่ไม่ล้น viewport
- ทุก workspace ทั้ง 6 เส้นทางที่ความกว้าง 320, 390, 768 และ 1440px ไม่เกิด horizontal document overflow
- ArrowLeft/ArrowRight/Home/End เปลี่ยนแท็บ explainability พร้อม URL hash, focus และ `aria-selected`
- mobile drawer รับ focus, วน Tab/Shift+Tab ภายใน และปิดด้วย Escape พร้อมคืน focus ให้ปุ่มเปิด

การตรวจ 320px พบ intrinsic grid overflow ในกราฟย่อยหน้าหลักฐานงานวิจัย จึงปรับ minimum width ของ grid children และขนาด select แล้วตรวจทั้ง 24 combinations ซ้ำจนผ่าน

ไฟล์หลักฐาน:

- `output/playwright/web-system-audit.json`
- `output/playwright/auth-desktop-after.png`
- `output/playwright/auth-mobile-after.png`
- `output/playwright/strategy-controls-after.png`
- `output/playwright/workspace-mobile-after.png`

## Browser smoke บน build ที่ FastAPI ให้บริการ

รัน frontend ที่ build แล้วผ่าน `http://127.0.0.1:8000/` ใน Chrome จริง โดยใช้ backend ที่กำลังทำงาน ไม่ mock endpoint วิเคราะห์เคส:

```sh
cd frontend
H2L_DASHBOARD_URL=http://127.0.0.1:8000/ \
CHROME_CDP_LIST_URL=http://127.0.0.1:9223/json/list \
node scripts/verify-ui-cdp.mjs
```

ผลรอบสมบูรณ์: **`status: ok` และ browser errors 0**. Browser รอบนี้ใช้ demo session ที่ลงชื่อเข้าแล้ว ส่วน fresh sign-in ตรวจแยกใน lightweight browser audit ข้างต้น

- ส่ง `POST /analyze` หนึ่งครั้งด้วย `h2l-hybrid`, Typhoon 2 L2 และ Top 15; การคลิกซ้ำระหว่างรอถูกปิดไว้ และไม่เกิดคำขอวิเคราะห์ซ้ำ
- ระหว่างรอแสดงสถานะ indeterminate, เวลาที่ผ่านไป และ snapshot ของค่าที่ส่งจริง โดยไม่แสดงเปอร์เซ็นต์หรือขั้นตอนปัจจุบันที่อนุมานจากเวลา
- ได้ผลประเด็นที่ต้องทบทวน 5 รายการ ทดสอบครบสถานะรับไว้ / ต้องทบทวน / ไม่นำไปใช้ พร้อมยืนยัน reviewer note และจำนวนสถานะราย finding ใน finalize payload
- เรียก audit preparation และ finalize ผ่าน UI สำเร็จ แล้วเปิดแท็บอธิบายภาษา, pipeline และเลือก node ใน semantic evidence map ได้
- เปลี่ยน Top-K ในงานวิจัยเป็น 10 แล้ว Top-K ของเคสยังเป็น 15; artifact ที่มีในชุดนี้บันทึก MAP ของ Top 15 เท่านั้น จึงแสดงว่า Top 1/3/5/10/20 ไม่มีข้อมูล ไม่ตีความช่องว่างเป็นผลประเมินจริง
- เปิดกราฟขั้นสูงครบ 4 มุมมอง ได้แก่ เส้นทางหลายมิติ, ผลต่างรายคู่, การกระจายรายเคส และคุณภาพ × เวลา โดยแต่ละมุมมอง render SVG จริง
- รายงานฉบับเต็มโหลดเมื่อเปิด disclosure และมีเนื้อหาใน iframe จริง
- เปลี่ยนการตั้งค่าเคสแล้วผลเดิมถูกพักและปุ่มส่ง review ถูกปิด จนกว่าจะวิเคราะห์ใหม่
- เปลี่ยนโหมดมืดได้ โดยสีพื้น textarea และ body เปลี่ยนจริง พร้อมบันทึก theme ใน localStorage

หลักฐานรอบนี้อยู่ที่ `output/playwright/production-ui-smoke.json` และ `output/playwright/production-ui-smoke.stderr` ซึ่งไฟล์ stderr ว่าง. การผ่านบน built app ที่ localhost ไม่ได้ยืนยันการ deploy ไปยัง public production domain

## Browser audit ขั้นตอนบัญชีสาธิต

หลังแก้ layout และข้อความบัญชี รันบน **final build ที่ `http://127.0.0.1:8000/`** ใน tab แยกด้วยข้อมูลสมมติทั้งหมด:

```sh
cd frontend
H2L_DASHBOARD_URL=http://127.0.0.1:8000/ \
CHROME_CDP_URL=http://127.0.0.1:9223 \
node scripts/audit-auth-flows.mjs
```

ผล **25/25 checks ผ่าน**, ไม่มี uncaught browser exceptions, ไม่มีคำขอเปลี่ยนแปลงข้อมูลไปบริการภายนอก และไม่มีการเรียก `/analyze` ในชุดนี้

- สมัครบัญชีนักวิจัยสมมติใหม่ ตรวจ required fields และลงชื่อเข้าใช้ด้วยบัญชีที่สร้างได้จริงใน localStorage
- ลืมรหัสผ่านและตั้งรหัสใหม่สำเร็จ จากนั้นยืนยันว่ารหัสเดิมถูกปฏิเสธ ส่วนรหัสใหม่ลงชื่อเข้าได้
- บัญชี supervisor ยังไม่มี session ก่อนกรอก OTP; รหัสผิดถูกปฏิเสธ รหัสสาธิตที่ถูกต้องสร้าง session และล้าง OTP ที่ใช้แล้ว
- ปุ่มสร้าง OTP ใหม่ถูกปิดในช่วง cooldown ที่รหัสยังใช้ได้; **ไม่ได้รอห้านาทีเพื่อทดสอบหมดอายุและสร้างรหัสใหม่ผ่าน UI**
- Google Workspace และ Hospital SSO สร้าง local profile ตรง provider ที่เลือก แล้ว logout ได้ทั้งคู่
- Logout ทุกเส้นทางล้าง session จริง และ script คืน user store ก่อนทดสอบเมื่อจบ
- หน้า registration, password reset และ OTP มี document/body width **320px** บน viewport 320px หลังแก้ `min-width` ของ auth grid child, form wrapper และให้ช่อง OTP ยืดหดได้
- ข้อความท้ายหน้าสมัครระบุการสร้างบัญชีภายในเบราว์เซอร์ทันที แทนคำอ้างเดิมว่าจะมีหน่วยงานตรวจข้อมูลภายในหนึ่งวัน

หลักฐาน: `output/playwright/auth-flows-audit.json`, `output/playwright/auth-flows-audit.stderr` ซึ่งว่าง และภาพที่ตรวจด้วยสายตา `output/playwright/auth-otp-mobile-final.png`. ผลนี้ยืนยันเฉพาะ **browser-local demonstrations** ไม่ใช่ผู้ให้บริการ OAuth, อีเมล, enterprise identity หรือ backend authorization จริง

## Automated checks

```sh
cd frontend
./node_modules/.bin/eslint src/auth
node --check scripts/audit-web-system.mjs
node --check scripts/verify-ui-cdp.mjs
node --check scripts/audit-auth-flows.mjs
node --test src/auth/*.test.mjs
```

ผลตรวจเฉพาะส่วนบัญชี: lint/check ผ่าน และ auth tests **4/4 ผ่าน** ครอบคลุม TTL 30 วัน, TTL 8 ชั่วโมงและ logout, recovery copy และ OTP gate. ผลรวม frontend/backend ทั้งระบบให้ดูส่วนสรุปการทดสอบรวมด้านล่าง

## ข้อจำกัดที่ต้องคงไว้ในคำอธิบายระบบ

- ระบบบัญชียังเป็น local demonstration ไม่ใช่การยืนยันตัวตนของหน่วยงาน และไม่คุ้มครอง API ด้วย server-side authorization
- รหัสผ่านสาธิตและ OTP เก็บใน localStorage จึงใช้เฉพาะข้อมูลสมมติ ไม่ควรใช้รหัสผ่านของบริการจริง
- การวิเคราะห์เคสเป็นผล runtime ส่วน MAP/MRR/nDCG เป็น artifact-backed benchmark ต้องไม่สลับความหมาย
- การเปิด control ได้และการผ่าน contract tests ไม่ใช่หลักฐานว่าโมเดลทุกรุ่นและทุกกลยุทธ์รันสดครบทุกข้อความเคส
- การทดสอบบน local host ไม่ใช่ผลยืนยันการติดตั้ง production หรือการเชื่อมต่อ OAuth, อีเมล หรือ HIS ภายนอก

## ผลรัน API และโมเดลจริง

รันกับ FastAPI ที่ `http://127.0.0.1:8000` โดยใช้ข้อความสังเคราะห์สำหรับตรวจระบบ ไม่ใช้ข้อมูลผู้รับบริการจริง:

| การตรวจ | ผล |
| --- | --- |
| Retrieval matrix: 8 strategies × Top-K 5/10/15/20 | **32/32 ผ่าน**; HTTP 200, จำนวนหลักฐานตรง K, วิธีที่ใช้จริงตรงวิธีที่ร้องขอ, ไม่เกิด HyDE/rerank fallback |
| ขอบเขต matrix ข้างต้น | ปิด L2 ทุกครั้งเพื่อแยกทดสอบ retrieval; ไม่ใช่ผลทดสอบทุกคู่ strategy × K × L2 model |
| L2 `h2l/typhoon2-8b-instruct:latest` | ผ่านการเรียกจริงด้วย `h2l-bm25`, Top 5, 29.671 วินาที; attempted=true, degraded=false, effective model ตรงรุ่นที่เลือก |
| L2 `h2l/typhoon2.1-gemma3-4b:latest` | ผ่านการเรียกจริงด้วย `h2l-bm25`, Top 5, 16.180 วินาที; attempted=true, degraded=false, effective model ตรงรุ่นที่เลือก |
| Analyze → audit → finalize → JSON/Markdown | ผ่าน; case ID, reviewer note และรหัสที่ผู้เชี่ยวชาญเพิ่มยังอยู่ในผลส่งออก |
| Encoded path traversal ผ่าน GET/HEAD | ตอบ 404 ทั้งสองวิธีหลังแก้ containment ของเส้นทาง static files |

หลักฐาน: `output/api-runtime-audit.json`, `output/api-workflow-audit.json` ส่วนผลคลิกใช้งานจริงแบบต่อเนื่องใน Chrome ให้ดูหัวข้อ browser smoke แยกจาก matrix นี้

## ความถูกต้องของ Dense Retrieval และคะแนน

ตรวจ source, runtime และเวกเตอร์ใน LanceDB จริง: backend ปัจจุบันเป็น LanceDB 0.25.1, embedding `intfloat/multilingual-e5-base`, มีเวกเตอร์เอกสาร 896 รายการ มิติ 768. Query ใช้ `normalize_embeddings=True` ใน `h2l/retriever.py` และขั้นสร้างดัชนี normalize เอกสารใน `scripts/index_documents.py`.

ผลตรวจ norms ของเวกเตอร์เอกสาร: ต่ำสุด 0.9999999404, สูงสุด 1.0000001192, คลาดจาก 1 สูงสุดประมาณ 1.19 × 10⁻⁷. ตรวจระยะจาก stored vectors โดยไม่เรียก LLM: LanceDB รายงาน 0.1909521669 เทียบ squared L2 ที่คำนวณตรง 0.1909521520 ต่างประมาณ 1.49 × 10⁻⁸.

ดังนั้นสมการที่ผู้ใช้เสนอใช้ได้กับเส้นทางนี้ ภายใต้เงื่อนไข unit vectors และระยะเป็น **squared L2**:

```latex
s_{\cos}(\mathbf q',\mathbf d)
=1-\frac{D_{\mathrm{sq}}(\mathbf q',\mathbf d)}{2},
\qquad \|\mathbf q'\|_2=\|\mathbf d\|_2=1.
```

ระบบยัง clamp ค่านี้เป็น `[0,1]` จึงเป็น **clipped cosine / dense score**; raw cosine มีช่วง `[-1,1]` และอาจติดลบได้. การ clamp ไม่ใช่การ rescale ด้วย `(cos+1)/2`. คะแนน Dense เป็นองค์ประกอบหนึ่งของ retrieval; Hybrid รวมอันดับด้วย RRF และผ่าน reranker จึงไม่เรียกคะแนนสุดท้ายทุก strategy ว่า cosine similarity.

หลักฐานเชิงตัวเลขและตำแหน่ง source: `output/dense-distance-audit.json`. ค่า `_distance` ที่ตรวจเป็น squared L2 อยู่แล้ว จึงไม่ยกกำลังสองซ้ำเมื่อนำเข้าการแปลงนี้.

## การแสดงผลและข้อแก้ด้านข้อมูล

- ปรับ shell และหน้าเข้าสู่ระบบเป็นรูปแบบเดียวกัน: navigation สีกรมท่า พื้นที่อ่านเรียบ การตั้งค่าขั้นสูงอยู่ใน disclosure, รองรับ dark mode และมือถือ
- เพิ่ม Evidence Atlas: **parallel coordinates, paired dumbbell, raincloud distribution และ Pareto frontier** จากผลที่บันทึกจริง 12 ระบบ รวมระบบ QE ซึ่งแยกจาก 8 strategies ที่เลือกวิเคราะห์สดได้
- กราฟมี numerical inspector, legend, ตารางค่าจริง และ CSV 180 แถว (12 ระบบ × 15 metrics); แสดงหน่วยและแหล่งข้อมูล ไม่สร้างค่าขึ้นแทน artifact ที่ขาด
- Atlas คง SVG กว้างพอให้อ่านป้าย: ขนาดตัวอักษรจริงต่ำสุดประมาณ 12.6px ที่ viewport 390px และ 14.78px ที่ 1440px พร้อมเลื่อนภายในกราฟและไม่ทำให้หน้าเว็บล้น
- กราฟคุณภาพเทียบเวลาในหน้าผลวิจัยคงความกว้าง 800px และเลื่อนภายในแผง พร้อมกล่องตัวเลขใต้กราฟที่ไม่บังป้าย; ตรวจ 320/390px แล้วตัวอักษรกราฟเล็กสุดประมาณ 12.63px และหน้าไม่ล้น ส่วนกราฟ Top-K คงตัวอักษรจริงอย่างน้อย 12px
- แก้กราฟ Top-K ที่ใช้คะแนน `@10` ใต้ป้าย Top 15 ให้เลือก metric cutoff ตรง K; `null` ไม่กลายเป็น 0, ไม่มีจุดหรือเส้นเชื่อมผ่านค่าที่ขาด และลบป้าย Top 5 “Optimal” ที่ไม่มีหลักฐานรองรับ
- ทดสอบกราฟ Top-K บน build จริง: MAP มีจุดจาก run ที่บันทึกจริง ส่วน nDCG@K ที่ไม่มี cutoff ตรงกันแสดงไม่มีข้อมูลและไม่วาดจุด; หน้าไม่ล้นที่ 320px
- แก้ confidence interval ของ small multiples ให้ ErrorBar รับระยะห่างจากค่าเฉลี่ย ไม่ใช่ขอบ interval ดิบ; ข้อมูลขาด/ผิดรูปไม่ถูกแสดงเป็น CI
- หน้ารอใช้ elapsed time และ snapshot ของคำขอจริง เลิกแสดง stage/percentage ที่เดาจากเวลา เพราะ `/analyze` ยังไม่ส่ง streaming stage updates
- ผลที่ใช้ fallback หรือ L2/HyDE/rerank ไม่ครบแสดง degraded พร้อมเหตุผล และไม่ cache เป็นผลสมบูรณ์; backend ไม่ปล่อย fallback metadata รั่วข้ามคำขอจาก Doc object ที่ใช้ร่วมกัน
- แก้ cache hit ข้าม requested strategy เมื่อ runtime ต้อง fallback: คำขอที่ effective strategy ต่างจาก requested strategy จะข้าม cache lookup จึงไม่หยิบ nominal BM25 ที่เคย cache ไว้มาตอบคำขอ Dense ที่ degraded; regression ยืนยันทั้ง provenance ของ fallback และ nominal cache ที่ยังทำงานได้
- การเปลี่ยนเคส, spans, strategy, L2 flag, L2 model หรือ Top-K ทำให้ผลเดิม stale และใช้ต่อใน audit/finalize ไม่ได้
- แก้ L2 prompt ที่เรียก `.get` บน taxonomy metadata ซึ่งไม่ใช่ dict; ไม่แก้ taxonomy, สูตร scoring หรือตัวเลขผลวิจัยเพื่อให้การทดสอบผ่าน

ภาพตรวจ: `output/playwright/workspace-desktop.png`, `workspace-mobile.png`, `workspace-dark-final.png`, `atlas-readable-1440.png`, `atlas-readable-390.png` และ `scaling-final-desktop.png`.

## ผลทดสอบรวมและประเด็นที่ยังค้าง

Frontend lint และ production build ผ่าน; build ยังแจ้งเตือน JavaScript chunks บางส่วนเกิน 500kB. VisualizationDashboard แยกโหลดภายหลังแล้ว แต่ยังมีโอกาสลดขนาด bundle ต่อได้.

Node suite รวม:

```sh
node --test frontend/tests/*.test.mjs frontend/src/services/*.test.mjs frontend/src/auth/*.test.mjs frontend/src/visualizations/*.test.mjs
```

ผล **67/67 ผ่าน** รวม tests ใหม่ของ analysis identity, degraded status, auth, Atlas และ exact Top-K/null-safe metrics. หลักฐาน `output/web-audit-node-tests.log`.

Python suite:

```sh
.venv/bin/python -m pytest tests/ -q \
  --deselect tests/test_strategy_differences.py::test_strategy_differences \
  --ignore=tests/test_hyde_baseline_config.py
```

ผลหลังเพิ่ม regression สำหรับ cache fallback **846 ผ่าน, 2 ไม่ผ่าน, 1 deselected**; ไม่ใช่ชุดทดสอบทั้งหมดผ่าน. สองรายการที่ยังไม่ผ่านตรวจยืนยันซ้ำจาก isolated `git archive HEAD` ที่ commit `99058c8151c5904314cefbf375772294aad605db` แล้วว่าเกิดก่อนงานปรับเว็บนี้:

1. `test_complex_social_crisis_case` คาดรหัส 1101 ใน filtered trace แต่ detector ไม่ได้ตรวจพบรหัสนี้
2. `test_methodology_formula_matches_the_implemented_scoring` คาด marker `S_{final}` ใน methodology ที่ยังไม่มี

ไม่แก้ taxonomy หรือเอกสารสูตรวิจัยเพื่อกลบสองผลนี้. หลักฐาน `output/web-audit-pytest-final.log`, `output/web-audit-baseline-failures.log`, `output/web-audit-research-followups.log`.

ไฟล์ HyDE configuration ที่แยกออกจาก suite ข้างต้นตรวจซ้ำแบบ isolated ด้วย `.venv/bin/python -m pytest tests/test_hyde_baseline_config.py -q`: **1/1 ผ่าน** (`output/web-audit-hyde-config.log`). ส่วน strategy-difference smoke ที่ deselect เป็นเส้นทาง orchestrator รุ่นเดิม (`h2l-dynamic`, `h2l-multihop`, `h2l-adaptive`) ไม่ใช่ 8 strategies ใน UI ที่ตรวจ live matrix รอบนี้.

ผลประเมินย้อนหลังบางชุดยังเก่า/ขาดไฟล์ เช่น benchmark/polarity, statistics/ablation และ progress ที่ taxonomy hash ไม่ตรงปัจจุบัน. UI คงคำเตือนและแหล่งข้อมูลไว้ รอบนี้ไม่ได้รัน benchmark งานวิจัยใหม่หรือสร้างผลทดแทน.

## สถานะหลังรีสตาร์ท API รอบสุดท้าย

หลังแก้ cache fallback และรีสตาร์ทด้วย source ล่าสุด ตรวจยืนยัน runtime `ready`, `/health` และหน้าเว็บตอบ HTTP 200 รวมทั้ง JavaScript/CSS ของ production build ล่าสุด. ส่งเคสสังเคราะห์ใหม่ด้วย BM25, L2 ปิด, Top 5 แล้วได้ผล `ok` พร้อมหลักฐาน 5 รายการ; ส่งคำขอเดิมซ้ำยืนยัน `served_from_cache` เปลี่ยนจาก false เป็น true และได้ case ID ใหม่ทั้งสองครั้ง. เก็บ source SHA-256 และรายละเอียดไว้ใน `output/web-final-runtime-check.json`.
