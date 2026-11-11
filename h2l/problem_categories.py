"""
Problem category mapping for retrieval filtering.
Comprehensive taxonomy covering all 107 problem codes (4-digit + ICD-10).

Architecture:
1. PROBLEM_TO_CATEGORIES: Maps 4-digit codes → semantic categories
2. DOCUMENT_CATEGORIES: Maps document filenames → categories they cover
3. CATEGORY_KEYWORDS: Keywords to detect categories from Thai queries
4. ICD10_TO_CATEGORIES: Maps ICD-10 codes → categories for medical diagnoses
"""

import logging
import re
from typing import Set, List, Dict

logger = logging.getLogger(__name__)

# ==================== PROBLEM CODE → CATEGORIES ====================
# Maps 4-digit problem codes to semantic categories for retrieval filtering

PROBLEM_TO_CATEGORIES = {
    # 01XX: Marital/Spousal Problems
    "0101": ["marital_conflict", "domestic_violence", "communication"],
    "0102": ["domestic_violence", "physical_abuse", "spousal_violence", "legal_rights"],
    "0103": ["marital_conflict", "cultural_differences"],
    "0104": ["marital_conflict", "family_responsibility"],
    "0105": ["marital_conflict", "infidelity"],
    "0106": ["marital_conflict", "sexual_problems"],
    "0107": ["marital_conflict"],

    # 02XX: Parent-Child Problems
    "0201": ["parenting", "child_behavior", "substance_abuse_family"],
    "0202": ["parenting", "child_neglect", "abandonment"],
    "0203": ["parenting", "parental_attitude"],
    "0204": ["sexual_abuse", "incest", "child_protection", "oscc"],
    "0205": ["adoption"],
    "0206": ["child_protection", "physical_abuse", "child_maltreatment", "legal_rights"],
    "0207": ["parenting", "developmental_needs"],
    "0208": ["parenting", "mental_health", "child_neglect"],
    "0209": ["parenting"],

    # 03XX: Family Disruption
    "0301": ["divorce", "marital_conflict", "legal_rights"],
    "0302": ["separation", "family_disruption"],
    "0303": ["bereavement", "loss", "grief"],
    "0304": ["missing_person", "crisis_intervention"],
    "0305": ["family_disruption"],

    # 04XX: Extended Family Problems
    "0401": ["extended_family", "family_conflict"],
    "0402": ["extended_family", "inheritance_dispute", "property_conflict"],
    "0403": ["extended_family", "in_law_problems"],
    "0404": ["extended_family"],

    # 05XX: Romantic Relationship Problems
    "0501": ["romantic_problems", "heartbreak"],
    "0502": ["romantic_problems", "relationship_conflict"],
    "0503": ["romantic_problems", "loss", "grief"],
    "0504": ["romantic_problems"],
    "0505": ["romantic_problems", "infidelity"],
    "0506": ["romantic_problems", "anxiety"],
    "0507": ["romantic_problems"],

    # 06XX: Sexual Problems
    "0601": ["sexual_abuse", "rape", "teen_pregnancy", "oscc", "legal_rights"],
    "0602": ["sexual_problems", "teen_pregnancy", "risky_behavior"],
    "0603": ["sexual_problems", "lgbtq", "gender_identity"],
    "0604": ["sexual_problems", "paraphilia"],
    "0605": ["sexual_problems"],

    # 07XX: Caregiver Burden
    "0701": ["elderly_care", "caregiver_burden", "caregiver_support"],
    "0702": ["caregiver_burden", "chronic_illness", "disability", "mental_health", "substance_abuse"],
    "0703": ["caregiver_burden"],

    # 08XX: Housing/Environment Problems
    "0801": ["homelessness", "emergency_relief", "housing", "poverty"],
    "0802": ["housing", "poor_living_conditions", "poverty"],
    "0803": ["housing", "unsafe_environment", "community_safety"],
    "0804": ["housing", "environmental_hazard", "pollution"],
    "0805": ["housing", "relocation"],
    "0806": ["housing", "forced_displacement", "eviction"],
    "0807": ["homelessness", "hospital_social_work", "discharge_planning"],
    "0808": ["housing"],

    # 09XX: Problems from Others Outside Family
    "0901": ["social_problems", "peer_conflict"],
    "0902": ["social_problems", "bullying", "harassment", "exploitation"],
    "0903": ["social_problems", "rejection"],
    "0904": ["social_problems", "loss", "grief"],
    "0905": ["social_problems"],

    # 10XX: Financial Problems
    "1001": ["poverty", "financial_crisis", "emergency_relief"],
    "1002": ["debt", "financial_crisis"],
    "1003": ["medical_indigent", "financial_crisis", "healthcare_access"],
    "1004": ["financial_crisis", "fraud", "scam"],
    "1005": ["financial_crisis"],

    # 11XX: Education Problems
    "1101": ["education", "truancy", "school_dropout"],
    "1102": ["education", "learning_disability", "special_needs"],
    "1103": ["education", "academic_failure"],
    "1104": ["education", "educational_opportunity", "poverty"],
    "1105": ["education", "school_problems", "bullying"],
    "1106": ["education"],

    # 12XX: Employment/Occupational Problems
    "1201": ["unemployment", "vocational_support", "poverty"],
    "1202": ["employment", "workplace_problems"],
    "1203": ["employment", "labor_rights", "exploitation"],
    "1204": ["employment", "job_instability"],
    "1205": ["employment"],

    # 13XX: Legal Problems
    "1301": ["legal_rights", "civil_law", "criminal_law"],
    "1302": ["legal_rights", "social_security", "labor_rights"],
    "1303": ["legal_rights", "disability", "mental_health"],
    "1304": ["legal_rights", "healthcare_access", "universal_coverage"],
    "1305": ["legal_rights", "undocumented", "civil_registration"],
    "1306": ["legal_rights", "migrant_worker", "cross_border"],
    "1307": ["legal_rights"],

    # 14XX: Barriers to Healthcare
    "1401": ["healthcare_access", "health_literacy", "treatment_adherence"],
    "1402": ["healthcare_access", "communication_barrier", "language"],
    "1403": ["healthcare_access", "stigma", "discrimination"],
    "1404": ["healthcare_access", "service_accessibility"],
    "1405": ["healthcare_access", "caregiver_unavailable"],
    "1406": ["healthcare_access", "family_refusal", "discharge_planning"],
    "1407": ["discharge_planning", "hospital_social_work", "complex_case"],
    "1408": ["healthcare_access"],

    # 15XX: Cultural/Belief/Political Problems
    "1501": ["cultural_belief", "health_belief", "traditional_medicine"],
    "1502": ["political_conflict"],
    "1503": ["discrimination", "lgbtq", "social_stigma"],
    "1504": ["cultural_adaptation", "migration"],
    "1505": ["cultural_belief"],

    # 16XX: Substance Abuse Problems
    "1601": ["substance_abuse", "alcohol_abuse", "cbtx", "rehabilitation"],
    "1602": ["substance_abuse", "drug_abuse", "cbtx", "rehabilitation"],
    "1603": ["substance_abuse", "diet_pills"],
    "1604": ["substance_abuse", "trafficking", "exploitation"],
    "1605": ["substance_abuse", "relapse", "cbtx"],
    "1606": ["substance_abuse"],

    # 17XX: Social Phenomena/Psychosocial Problems
    "1701": ["teen_pregnancy", "unwanted_pregnancy", "reproductive_health"],
    "1702": ["teen_pregnancy", "adolescent_health", "education_continuity"],
    "1703": ["labor_exploitation", "child_labor", "migrant_worker"],
    "1704": ["human_trafficking", "prostitution", "exploitation"],
    "1705": ["chronic_illness", "stigma", "mental_health"],
    "1706": ["disaster", "crisis_intervention", "trauma"],
    "1707": ["terrorism", "crisis_intervention", "trauma"],
    "1708": ["accident", "trauma", "crisis_intervention"],
    "1709": ["psychosocial"],

    # ICD-10 Mental Health Codes
    "F20-F29": ["mental_health", "psychosis", "psychiatric_care"],
    "F20": ["mental_health", "schizophrenia", "psychiatric_care"],
    "F23": ["mental_health", "acute_psychosis", "psychiatric_care"],
    "F32-F33": ["mental_health", "depression", "suicide_risk"],
    "F31": ["mental_health", "bipolar", "psychiatric_care"],
    "F43.0": ["mental_health", "acute_stress", "crisis_intervention"],
    "F43.1": ["mental_health", "ptsd", "trauma"],
    "F43.2": ["mental_health", "adjustment_disorder", "stress"],
    "F41.0": ["mental_health", "panic_disorder", "anxiety"],
    "F40.0": ["mental_health", "agoraphobia", "anxiety"],
    "F42": ["mental_health", "ocd", "psychiatric_care"],
    "F45": ["mental_health", "somatic_symptom", "anxiety"],
    "F50.0": ["mental_health", "anorexia", "eating_disorder"],
    "F51.0": ["mental_health", "insomnia", "sleep_disorder"],
    "F60.3": ["mental_health", "borderline_personality", "psychiatric_care"],
    "F91": ["mental_health", "conduct_disorder", "psychiatric_care"],

    # Local reported-behavior concepts, not ICD-10 diagnoses.
    "LOCAL_NSSI": ["mental_health", "self_harm", "crisis_intervention"],
    "LOCAL_STIMULANT_USE": ["substance_abuse", "stimulant_use", "methamphetamine"],

    # ICD-10 Substance Abuse Codes
    "F10.1": ["substance_abuse", "alcohol_abuse"],
    "F10.2": ["substance_abuse", "alcohol_dependence", "cbtx"],
    "F11.2": ["substance_abuse", "opioid_dependence", "heroin"],
    "F12.5": ["substance_abuse", "cannabis_psychosis"],
    "F14.2": ["substance_abuse", "cocaine_dependence"],
    "F15.1": ["substance_abuse", "stimulant_abuse", "methamphetamine"],
    "F15.2": ["substance_abuse", "stimulant_dependence", "methamphetamine", "cbtx"],
    "F17": ["substance_abuse", "tobacco_dependence"],

    # ICD-10 Suicide/Self-Harm Codes
    "X60-X84": ["mental_health", "suicide_risk", "crisis_intervention", "self_harm"],

    # ICD-10 Abuse/Violence Codes
    "T74": ["abuse", "violence", "trauma"],
    "T74.0": ["child_neglect", "neglect", "child_protection"],
    "T74.1": ["physical_abuse", "violence", "domestic_violence"],
    "T74.2": ["sexual_abuse", "violence", "oscc"],

    # ICD-10 Social Problem Codes
    "Z59": ["housing", "poverty", "homelessness"],
    "Z59.0": ["homelessness", "emergency_relief"],
    "Z59.8": ["migrant_worker", "cross_border"],
    "Z60.0": ["social_problems", "adjustment_disorder"],
    "Z60.2": ["social_isolation", "loneliness"],
    "Z61.0": ["child_protection", "abandonment"],
    "Z62.82": ["parenting", "parent_child_conflict"],
    "Z63": ["family_conflict", "family_disruption"],
    "Z63.0": ["marital_conflict", "relationship_problems"],
    "Z63.4": ["bereavement", "loss", "caregiver_loss"],
    "Z63.5": ["abandonment", "no_caregiver", "discharge_planning"],
    "Z64.0": ["confidentiality", "disclosure"],
    "Z65.1": ["ex_prisoner", "reintegration"],

    # ICD-10 Pregnancy Codes
    "Z32.1": ["teen_pregnancy", "unmarried_pregnancy"],
    "Z32.2": ["unwanted_pregnancy", "reproductive_health"],

    # ICD-10 Infectious Disease Codes
    "Z20.1": ["tuberculosis", "infectious_disease"],
    "A15": ["tuberculosis", "infectious_disease"],
    "A64": ["sti", "sexual_health"],
    "B18.2": ["hepatitis_c", "chronic_illness"],
    "B20": ["hiv", "chronic_illness", "stigma"],

    # ICD-10 Chronic Disease Codes (NCDs)
    "E05": ["hyperthyroidism", "chronic_illness"],
    "E11": ["diabetes", "chronic_illness"],
    "E11.3": ["diabetes", "kidney_disease", "chronic_illness"],
    "E11.5": ["diabetes", "diabetic_foot", "chronic_illness"],
    "E46": ["malnutrition", "poverty"],
    "E78.0": ["hyperlipidemia", "chronic_illness"],
    "E78.5": ["metabolic_syndrome", "chronic_illness"],

    "I10": ["hypertension", "chronic_illness"],
    "I25.1": ["ischemic_heart_disease", "chronic_illness"],
    "I64": ["stroke", "chronic_illness"],
    "I69": ["stroke_sequelae", "disability", "chronic_illness"],

    "J18": ["pneumonia"],
    "J44": ["copd", "chronic_illness"],

    "K40": ["hernia"],
    "K71": ["drug_induced_hepatitis"],

    "C18-C20": ["colorectal_cancer", "chronic_illness"],
    "C22": ["liver_cancer", "chronic_illness"],
    "C34": ["lung_cancer", "chronic_illness"],
    "C50": ["breast_cancer", "chronic_illness"],

    # ICD-10 Neurological Codes
    "F03": ["dementia", "elderly_care", "cognitive_impairment"],
    "F70": ["intellectual_disability", "disability"],
    "F70-F79": ["intellectual_disability", "disability"],
    "F72": ["severe_intellectual_disability", "disability"],
    "F84.0": ["autism", "disability", "special_needs"],

    "G12.2": ["als", "disability", "palliative_care"],
    "G20": ["parkinsons", "elderly_care", "chronic_illness"],
    "G30": ["alzheimers", "elderly_care", "dementia"],
    "G35": ["multiple_sclerosis", "disability", "chronic_illness"],
    "G40": ["epilepsy", "chronic_illness"],
    "G71.0": ["muscular_dystrophy", "disability"],
    "G80.0": ["cerebral_palsy", "disability"],
    "G81": ["hemiplegia", "disability", "stroke_sequelae"],
    "G82.5": ["quadriplegia", "disability", "palliative_care"],

    # ICD-10 Sensory/Physical Disability Codes
    "H54.0": ["blindness", "disability"],
    "H91.9": ["deafness", "disability", "communication_barrier"],

    "S01.0": ["head_injury"],
    "S42": ["fracture", "injury"],
    "S72.0": ["hip_fracture", "elderly_care"],

    "T14.9": ["injury"],
    "T30": ["burn_injury"],
    "T91.3": ["old_paralysis", "disability"],

    "Z89.2": ["amputation", "disability"],

    # ICD-10 Skin/Wound Codes
    "L03": ["infected_wound"],
    "L30": ["hand_dermatitis"],
    "L89": ["pressure_ulcer", "bedsore", "elderly_care"],
    "L89.3": ["severe_pressure_ulcer", "palliative_care"],
    "L89.4": ["severe_pressure_ulcer", "palliative_care"],

    # ICD-10 Other
    "N39.0": ["uti"],
    "R54": ["frailty", "elderly_care"],
}


# ==================== DOCUMENT → CATEGORIES ====================
# Maps source document filenames to the categories they cover

DOCUMENT_CATEGORIES = {
    # Legal Acts - Child Protection
    "พรบ_คุ้มครองเด็ก": [
        "child_protection", "legal_rights", "physical_abuse", "sexual_abuse",
        "child_neglect", "abandonment", "emergency_care", "child_maltreatment"
    ],

    # Legal Acts - Domestic Violence
    "พรบ_คุ้มครองผู้ถูกกระทำด้วยความรุนแรง": [
        "domestic_violence", "physical_abuse", "spousal_violence", "child_protection",
        "legal_rights", "violence", "abuse", "trauma"
    ],

    # Legal Acts - Mental Health
    "พรบ_สุขภาพจิต": [
        "mental_health", "psychiatric_care", "legal_rights", "involuntary_admission",
        "psychosis", "schizophrenia", "mental_health_rights"
    ],

    # Legal Acts - Substance Abuse
    "ประมวลกฎหมายยาเสพติด": [
        "substance_abuse", "drug_abuse", "alcohol_abuse", "cbtx", "rehabilitation",
        "treatment", "legal_rights"
    ],

    # Legal Acts - Teen Pregnancy
    "พรบ_การป้องกันและแก้ไขปัญหาการตั้งครรภ์": [
        "teen_pregnancy", "adolescent_health", "reproductive_health", "option_counseling",
        "education_continuity", "welfare", "legal_rights"
    ],

    # Legal Acts - Elderly
    "พรบ_ผู้สูงอายุ": [
        "elderly_care", "welfare", "caregiver_support", "legal_rights",
        "elderly_rights", "pension"
    ],

    # Legal Acts - Disability
    "พรบ_ส่งเสริมและพัฒนาคุณภาพชีวิตคนพิการ": [
        "disability", "welfare", "employment", "vocational_training", "legal_rights",
        "disability_rights", "assistive_devices"
    ],

    # Welfare Regulations
    "ระเบียบกระทรวง_พม_เงินสงเคราะห์": [
        "emergency_relief", "welfare", "poverty", "financial_crisis",
        "homelessness", "housing"
    ],

    # OSCC Manual
    "คู่มือศูนย์พึ่งได้_OSCC": [
        "oscc", "sexual_abuse", "rape", "domestic_violence", "child_protection",
        "trauma", "crisis_intervention", "forensic_examination"
    ],

    # Clinical Practice Standards
    "มาตรฐานการปฏิบัติงานคลินิกสังคมสงเคราะห์": [
        "clinical_social_work", "assessment", "intervention", "case_management",
        "discharge_planning", "documentation", "professional_standards"
    ],

    # Medical Social Work Tools
    "เครื่องมือการปฏิบัติงานสังคมสงเคราะห์ทางการแพทย์": [
        "medical_social_work", "hospital_social_work", "assessment_tools",
        "discharge_planning", "case_management", "psychosocial_assessment"
    ],

    # Assessment Tools Manual
    "คู่มือเครื่องมือประเมินมาตรฐาน_ADL_CSI_2Q9Q8Q_DMETHOD_MDT": [
        "assessment_tools", "adl_assessment", "caregiver_burden", "mental_health",
        "suicide_risk", "discharge_planning", "mdt", "geriatric_assessment"
    ],

    # Service Design Guidelines (PST)
    "แนวทางการออกแบบบริการทางสังคม_PST": [
        "service_design", "intervention_planning", "case_management",
        "problem_solving", "treatment_planning", "clinical_social_work"
    ],

    # Poverty Relief Guidelines
    "คู่มือแนวทางการสงเคราะห์ผู้ยากไร้": [
        "poverty", "emergency_relief", "welfare", "financial_crisis",
        "basic_needs", "homelessness"
    ],
}


# ==================== CATEGORY KEYWORDS ====================
# Thai keywords to detect problem categories from query text

CATEGORY_KEYWORDS = {
    # Child Protection & Abuse
    "child_protection": [
        "เด็ก", "ทารุณกรรม", "ทำร้ายเด็ก", "แยกตัวเด็ก", "คุ้มครองเด็ก",
        "ทอดทิ้งเด็ก", "ละเลยเด็ก", "เด็กถูกทำร้าย"
    ],
    "physical_abuse": [
        "ทำร้ายร่างกาย", "บาดแผล", "ทุบตี", "ตบตี", "ทำร้าย", "รอยฟกช้ำ",
        "บาดเจ็บ", "พบรอยแผล", "ทำโทษเกินเหตุ", "ใช้ความรุนแรง"
    ],
    "sexual_abuse": [
        "ล่วงละเมิดทางเพศ", "กระทำอนาจาร", "ข่มขืน", "ล่วงเกิน",
        "ถูกกระทำชำเรา", "เพศสัมพันธ์ในสายเลือด", "incest"
    ],
    "child_neglect": [
        "ไม่ดูแลเด็ก", "ปล่อยปละละเลย", "ไม่เลี้ยงดู", "ขาดการดูแล",
        "ทอดทิ้ง", "ไม่มีคนดูแล", "ละเลย"
    ],

    # Domestic Violence
    "domestic_violence": [
        "ความรุนแรงในครอบครัว", "DV", "ทำร้ายคู่สมรส", "สามีทำร้าย",
        "ภรรยาทำร้าย", "ความรุนแรงในบ้าน"
    ],
    "spousal_violence": [
        "สามีตี", "ภรรยาตี", "คู่สมรสทำร้าย", "แฟนทำร้าย",
        "บีบคอภรรยา", "บีบคอสามี"
    ],

    # Mental Health
    "mental_health": [
        "จิตเวช", "ซึมเศร้า", "โรคจิต", "สุขภาพจิต", "ป่วยจิตเวช",
        "โรคทางจิต", "ปัญหาสุขภาพจิต"
    ],
    "suicide_risk": [
        "ฆ่าตัวตาย", "อยากตาย", "คิดสั้น", "กรีดข้อมือ", "แขวนคอ",
        "ทำร้ายตัวเอง", "หมดหวัง", "ไม่อยากมีชีวิต", "คิดจะฆ่าตัวตาย"
    ],
    "depression": [
        "ซึมเศร้า", "เศร้า", "ไม่มีความสุข", "หมดหวัง", "เบื่อชีวิต"
    ],
    "psychosis": [
        "จิตเภท", "โรคจิต", "หลอน", "หูแว่ว", "ประสาทหลอน",
        "คลุ้มคลั่ง", "อาละวาด", "เสียสติ"
    ],
    "anxiety": [
        "วิตกกังวล", "กังวล", "เครียด", "นอนไม่หลับ", "ความเครียด"
    ],

    # Substance Abuse
    "substance_abuse": [
        "สารเสพติด", "ยาเสพติด", "ยาบ้า", "เฮโรอีน", "กัญชา",
        "ติดยา", "เสพยา", "เล่นยา", "ไอซ์", "เมทแอมเฟตามีน"
    ],
    "alcohol_abuse": [
        "สุรา", "แอลกอฮอล์", "เหล้า", "เบียร์", "ดื่มสุรา", "ติดสุรา",
        "เมาสุรา", "ขี้เมา", "ดื่มเหล้า", "กินเหล้า"
    ],
    "cbtx": [
        "CBTx", "บำบัด", "ฟื้นฟู", "เลิกยา", "บำบัดยาเสพติด",
        "ค่ายบำบัด", "บำบัดแบบชุมชน"
    ],

    # Teen Pregnancy
    "teen_pregnancy": [
        "ตั้งครรภ์", "แม่วัยรุ่น", "ท้อง", "คลอดบุตร", "ท้องไม่พร้อม",
        "วัยรุ่นตั้งครรภ์", "พ่อแม่วัยใส", "ท้องตอนเด็ก"
    ],
    "reproductive_health": [
        "ตั้งครรภ์", "ฝากครรภ์", "คุมกำเนิด", "ทำแท้ง", "สุขภาพเจริญพันธุ์"
    ],
    "option_counseling": [
        "ให้คำปรึกษา", "ทางเลือก", "การตัดสินใจ", "เลือกทางเลือก"
    ],

    # Elderly Care
    "elderly_care": [
        "ผู้สูงอายุ", "สูงวัย", "คนแก่", "ผู้เฒ่า", "คนชรา",
        "ผู้สูงอายุติดเตียง", "ดูแลผู้สูงอายุ"
    ],
    "caregiver_burden": [
        "ภาระดูแล", "caregiver burden", "เหนื่อยดูแล", "เครียดดูแล",
        "ดูแลไม่ไหว", "ผู้ดูแลเหนื่อย", "CSI"
    ],
    "dementia": [
        "สมองเสื่อม", "ความจำเสื่อม", "อัลไซเมอร์", "dementia", "alzheimer"
    ],

    # Disability
    "disability": [
        "คนพิการ", "ทุพพลภาพ", "พิการ", "ผู้พิการ", "บกพร่อง"
    ],
    "physical_disability": [
        "อัมพาต", "เดินไม่ได้", "ขาหัก", "แขนหัก", "แขนขาด", "ขาด"
    ],
    "intellectual_disability": [
        "บกพร่องทางสติปัญญา", "พิการทางสติปัญญา", "IQ ต่ำ"
    ],
    "sensory_disability": [
        "ตาบอด", "หูหนวก", "พูดไม่ได้", "ใบ้"
    ],

    # Financial/Housing
    "poverty": [
        "ยากจน", "ไม่มีเงิน", "ขัดสน", "ลำบาก", "ไม่มีจะกิน",
        "หาเช้ากินค่ำ", "รายได้ไม่พอ", "ฐานะยากจน"
    ],
    "homelessness": [
        "ไม่มีบ้าน", "ไม่มีที่อยู่", "เร่ร่อน", "homeless", "ไร้ที่พึ่ง",
        "นอนท้ายกระบะ", "พักในที่สาธารณะ", "จรจัด"
    ],
    "emergency_relief": [
        "ฉุกเฉิน", "ต้องการความช่วยเหลือ", "เงินสงเคราะห์",
        "ช่วยเหลือเร่งด่วน", "ภาวะฉุกเฉิน"
    ],
    "debt": [
        "หนี้", "มีหนี้", "เป็นหนี้", "หนี้สิน", "ค้างชำระ", "ติดหนี้"
    ],
    "medical_indigent": [
        "ค่ารักษา", "ค่าพยาบาล", "จ่ายไม่ไหว", "ส่วนเกินค่ารักษา",
        "ไม่มีเงินรักษา"
    ],

    # Education
    "education": [
        "การศึกษา", "เรียน", "โรงเรียน", "ค่าเทอม", "การศึกษา"
    ],
    "school_dropout": [
        "หนีเรียน", "โดดเรียน", "ออกจากโรงเรียน", "เรียนไม่จบ",
        "ไม่ได้เรียน", "ขาดเรียน"
    ],
    "learning_disability": [
        "บกพร่องทางการเรียนรู้", "LD", "สมาธิสั้น", "ADHD",
        "เรียนไม่ทัน"
    ],

    # Employment
    "unemployment": [
        "ว่างงาน", "ตกงาน", "ไม่มีงาน", "ไม่มีงานทำ", "หางานไม่ได้"
    ],
    "labor_exploitation": [
        "ถูกเอาเปรียบ", "หลอกขายแรงงาน", "เอาเปรียบแรงงาน",
        "ถูกกดขี่", "ค้างค่าแรง"
    ],

    # Healthcare Access
    "healthcare_access": [
        "เข้าถึงยาก", "ไม่สะดวก", "ไม่ได้รับการรักษา",
        "การเข้าถึงบริการ"
    ],
    "treatment_adherence": [
        "ไม่กินยา", "ไม่มาตามนัด", "ขาดนัด", "ไม่ร่วมมือรักษา",
        "กินยาไม่สม่ำเสมอ"
    ],
    "discharge_planning": [
        "จำหน่ายยาก", "D-METHOD", "discharge planning", "ส่งต่อ",
        "ไม่มีที่รับ"
    ],

    # Trauma/Crisis
    "trauma": [
        "บาดแผลทางใจ", "trauma", "PTSD", "ประสบเหตุการณ์ร้ายแรง"
    ],
    "crisis_intervention": [
        "วิกฤต", "ฉุกเฉิน", "ต้องการความช่วยเหลือทันที",
        "สถานการณ์วิกฤต"
    ],
    "disaster": [
        "ภัยพิบัติ", "น้ำท่วม", "ไฟไหม้", "แผ่นดินไหว", "ภัยธรรมชาติ"
    ],

    # Legal/Rights
    "legal_rights": [
        "สิทธิ", "กฎหมาย", "ถูกจับ", "ฟ้องร้อง", "ดำเนินคดี",
        "ผิดกฎหมาย"
    ],
    "undocumented": [
        "ไม่มีสถานะ", "ไม่มีบัตรประชาชน", "ไม่มีทะเบียนบ้าน",
        "ตกหล่น"
    ],
    "migrant_worker": [
        "แรงงานข้ามชาติ", "ต่างด้าว", "ต่างชาติ", "เมียนมา",
        "กัมพูชา", "ลาว"
    ],

    # OSCC/Forensic
    "oscc": [
        "ศูนย์พึ่งได้", "OSCC", "one stop crisis", "ตรวจนิติเวช"
    ],

    # Clinical Social Work
    "assessment_tools": [
        "ADL", "Barthel", "CSI", "2Q", "9Q", "8Q", "D-METHOD",
        "MDT", "ASSIST", "แบบประเมิน"
    ],
    "case_management": [
        "บริหารจัดการราย", "case management", "แผนการช่วยเหลือ",
        "ติดตามราย"
    ],
}


# ==================== HELPER FUNCTIONS ====================

def detect_categories_from_query(query: str, min_keyword_match: int = 1) -> Set[str]:
    """
    Detect problem categories from Thai query text.

    Args:
        query: Thai query text
        min_keyword_match: Minimum number of keywords to match before including category

    Returns:
        Set of detected category names
    """
    categories = set()
    query_lower = query.lower()

    for category, keywords in CATEGORY_KEYWORDS.items():
        match_count = sum(1 for kw in keywords if kw.lower() in query_lower)
        if match_count >= min_keyword_match:
            categories.add(category)
            logger.debug(f"Detected category '{category}' ({match_count} keyword matches)")

    return categories


def get_document_categories(source_doc: str) -> Set[str]:
    """
    Get semantic categories for a source document.

    Args:
        source_doc: Source document filename (from chunk metadata)

    Returns:
        Set of category names this document covers
    """
    categories = set()

    # Exact match
    if source_doc in DOCUMENT_CATEGORIES:
        categories.update(DOCUMENT_CATEGORIES[source_doc])
        return categories

    # Partial match (document name might have extra characters)
    for doc_pattern, cats in DOCUMENT_CATEGORIES.items():
        if doc_pattern in source_doc or source_doc in doc_pattern:
            categories.update(cats)
            logger.debug(f"Matched document '{source_doc}' to pattern '{doc_pattern}'")
            return categories

    logger.warning(f"No category mapping found for document: '{source_doc}'")
    return categories


def get_problem_code_categories(problem_code: str) -> Set[str]:
    """
    Get categories for a specific problem code.

    Args:
        problem_code: 4-digit problem code or ICD-10 code (e.g., "0206", "F20", "X60-X84")

    Returns:
        Set of category names for this problem
    """
    if problem_code in PROBLEM_TO_CATEGORIES:
        return set(PROBLEM_TO_CATEGORIES[problem_code])

    logger.debug(f"No category mapping for problem code: '{problem_code}'")
    return set()


def should_include_document(
    doc_categories: Set[str],
    query_categories: Set[str],
    min_overlap: int = 1,
    strict_mode: bool = False
) -> bool:
    """
    Check if document should be included based on category overlap.

    Args:
        doc_categories: Categories the document covers
        query_categories: Categories detected from query
        min_overlap: Minimum number of overlapping categories required
        strict_mode: If True, require higher overlap (2+ categories)

    Returns:
        True if document should be included in results
    """
    # If no categories detected from query, include all documents (fallback)
    if not query_categories:
        return True

    # If document has no categories, exclude it (unmapped document)
    if not doc_categories:
        logger.warning("Document has no categories - excluding")
        return False

    # Calculate overlap
    overlap = doc_categories & query_categories
    overlap_count = len(overlap)

    # Apply strict mode threshold
    required_overlap = 2 if strict_mode else min_overlap

    if overlap_count >= required_overlap:
        logger.debug(
            f"Document included: {overlap_count} overlapping categories {overlap}"
        )
        return True
    else:
        logger.debug(
            f"Document excluded: only {overlap_count} overlapping categories "
            f"(required: {required_overlap})"
        )
        return False


def log_filtering_decision(
    query: str,
    query_categories: Set[str],
    doc_id: str,
    doc_source: str,
    doc_categories: Set[str],
    included: bool,
    overlap: Set[str]
) -> None:
    """
    Log detailed filtering decision for debugging.

    Args:
        query: Original query text
        query_categories: Categories detected from query
        doc_id: Document chunk ID
        doc_source: Source document name
        doc_categories: Categories the document covers
        included: Whether document was included
        overlap: Overlapping categories
    """
    decision = "INCLUDED" if included else "EXCLUDED"
    logger.info(
        f"[FILTER] {decision} | "
        f"Query: '{query[:50]}...' | "
        f"Doc: {doc_source} | "
        f"Query cats: {query_categories} | "
        f"Doc cats: {doc_categories} | "
        f"Overlap: {overlap} ({len(overlap)})"
    )
