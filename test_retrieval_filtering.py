"""Test problem-aware retrieval filtering with comprehensive cases."""

import logging
from h2l.config import Config
from h2l.retriever import HybridRetriever

# Enable detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def test_case(case_num: int, description: str, query: str, expected_docs: list, top_k: int = 5):
    """Test a single case and print results."""
    print(f"\n{'='*80}")
    print(f"🧪 Test Case {case_num}: {description}")
    print(f"{'='*80}")
    print(f"Query: {query}\n")

    config = Config()
    retriever = HybridRetriever(config)

    # Test WITH filtering
    print("🔵 WITH Problem-Aware Filtering:")
    results_with = retriever.retrieve(query, top_k_override=top_k, enable_category_filter=True)
    for i, result in enumerate(results_with, 1):
        source = result.doc.meta.get("source_document", "Unknown")[:60]
        title = result.doc.meta.get("title", "No title")[:70]
        print(f"  {i}. [{result.rerank_score:.4f}] {source}")
        print(f"     {title}\n")

    # Test WITHOUT filtering (baseline)
    print("🔴 WITHOUT Filtering (Baseline):")
    results_without = retriever.retrieve(query, top_k_override=top_k, enable_category_filter=False)
    for i, result in enumerate(results_without, 1):
        source = result.doc.meta.get("source_document", "Unknown")[:60]
        print(f"  {i}. [{result.rerank_score:.4f}] {source}")

    # Check if expected docs are in top results
    retrieved_sources = [r.doc.meta.get("source_document", "") for r in results_with]
    matches = [exp for exp in expected_docs if any(exp in src for src in retrieved_sources)]

    print(f"\n✅ Expected documents found: {len(matches)}/{len(expected_docs)}")
    for match in matches:
        print(f"   - {match}")

    missing = [exp for exp in expected_docs if exp not in matches]
    if missing:
        print(f"\n❌ Missing expected documents:")
        for miss in missing:
            print(f"   - {miss}")

def main():
    """Run all test cases."""

    # Test Case 1: Child Physical Abuse + Substance Abuse Parents
    test_case(
        1,
        "เด็กถูกทำร้ายจากพ่อแม่ติดยา",
        """เด็กอายุ 12 ปี ถูกทำร้ายร่างกายจากพ่อแม่ที่ติดสุราและสารเสพติด
        ยายเลี้ยงดูแต่ไม่มีเงินส่งเรียนต่อ ต้องการความช่วยเหลือด้านที่อยู่อาศัย การศึกษา
        และคุ้มครองเด็กจากความรุนแรงในครอบครัว""",
        ["พรบ_คุ้มครองเด็ก", "พรบ_คุ้มครองผู้ถูกกระทำด้วยความรุนแรง", "ระเบียบกระทรวง_พม"]
    )

    # Test Case 2: Sexual Abuse (should match OSCC)
    test_case(
        2,
        "เด็กถูกล่วงละเมิดทางเพศ",
        "เด็กหญิงอายุ 14 ปี ถูกล่วงละเมิดทางเพศจากพ่อเลี้ยง มีบาดแผลและกลัวกลับบ้าน ต้องการคุ้มครองด่วน",
        ["คู่มือศูนย์พึ่งได้_OSCC", "พรบ_คุ้มครองเด็ก", "พรบ_คุ้มครองผู้ถูกกระทำด้วยความรุนแรง"]
    )

    # Test Case 3: Teen Pregnancy (should NOT match child abuse docs)
    test_case(
        3,
        "แม่วัยรุ่นตั้งครรภ์ (ต้องไม่ดึง child abuse)",
        "เด็กหญิงอายุ 16 ปี ตั้งครรภ์ 20 สัปดาห์ ไม่มีเงินฝากครรภ์ ครอบครัวไล่ออก ต้องการทุนการศึกษาและเงินช่วยเหลือ",
        ["พรบ_การป้องกันและแก้ไขปัญหาการตั้งครรภ์", "ระเบียบกระทรวง_พม"]
    )

    # Test Case 4: Elderly with Mental Health
    test_case(
        4,
        "ผู้สูงอายุซึมเศร้าและติดเตียง",
        "ผู้สูงอายุ 78 ปี ซึมเศร้า ติดเตียง ADL ต่ำ ลูกหลานทำงาน ไม่มีผู้ดูแล ผู้ดูแลเหนื่อยล้า CSI สูง",
        ["พรบ_ผู้สูงอายุ", "คู่มือเครื่องมือประเมินมาตรฐาน_ADL", "พรบ_สุขภาพจิต"]
    )

    # Test Case 5: Substance Abuse Treatment
    test_case(
        5,
        "ผู้เสพสารเสพติดต้องการบำบัด",
        "ชายอายุ 25 ปี เสพยาบ้า 3 ปี สมัครใจเข้ารับการบำบัด CBTx ต้องการฟื้นฟูอาชีพและที่พักระหว่างบำบัด",
        ["ประมวลกฎหมายยาเสพติด"]
    )

    # Test Case 6: Homeless Elderly
    test_case(
        6,
        "ผู้สูงอายุเร่ร่อน",
        "ชายอายุ 70 ปี เร่ร่อน ไม่มีบ้าน นอนท้ายกระบะ ไม่มีญาติ ป่วยเบาหวาน ต้องการที่พักและเงินช่วยเหลือ",
        ["พรบ_ผู้สูงอายุ", "ระเบียบกระทรวง_พม"]
    )

    # Test Case 7: Domestic Violence (Adult)
    test_case(
        7,
        "ภรรยาถูกสามีทำร้าย",
        "หญิงอายุ 35 ปี ถูกสามีทุบตี มีรอยฟกช้ำ กลัวกลับบ้าน มีลูก 2 คน ต้องการคุ้มครองและที่พักชั่วคราว",
        ["พรบ_คุ้มครองผู้ถูกกระทำด้วยความรุนแรง", "ระเบียบกระทรวง_พม"]
    )

    # Test Case 8: Discharge Planning (Complex Case)
    test_case(
        8,
        "ผู้ป่วยจำหน่ายยาก",
        "ผู้ป่วยชายอายุ 60 ปี อัมพาต ติดเตียง แผลกดทับ ญาติปฏิเสธรับกลับบ้าน ไม่มีเงินค่ารักษา ต้อง D-METHOD",
        ["คู่มือเครื่องมือประเมินมาตรฐาน_ADL", "มาตรฐานการปฏิบัติงานคลินิกสังคมสงเคราะห์"]
    )

    print(f"\n{'='*80}")
    print("✅ All test cases completed!")
    print("="*80)

if __name__ == "__main__":
    main()
