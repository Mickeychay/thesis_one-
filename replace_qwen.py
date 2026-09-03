import re

files_replacements = {
    "md_report/thesis_full_ch1_intro.md": [
        ("L2 ใช้ Qwen2.5 7B ผ่าน Ollama", "L2 ใช้ Typhoon 2 8B และ Gemma 3 4B ผ่าน Ollama")
    ],
    "md_report/thesis_full_ch2_lit_review.md": [
        ("ได้แก่ GPT (OpenAI), LLaMA (Meta), และ Qwen (Alibaba)", "ได้แก่ GPT (OpenAI), LLaMA (Meta), และ Gemma (Google)"),
        ("ระบบ H2L เลือกใช้ **Qwen2.5 (7B parameters)**", "ระบบ H2L เลือกใช้ **Typhoon 2 (8B parameters)** และ **Gemma 3 (4B parameters)**")
    ],
    "md_report/thesis_full_ch5_conclusion.md": [
        ("(`Qwen2.5-7B`, `Typhoon2-8B`, `Typhoon-Gemma3-4B`)", "(`Typhoon2-8B`, `Typhoon-Gemma3-4B`)"),
        ("14.37, 22.25 และ 20.85 วินาทีสำหรับ Qwen, Typhoon 8B และ Typhoon-Gemma3 ตามลำดับ", "15.8 และ 26.5 วินาทีสำหรับ Gemma 3 และ Typhoon 8B ตามลำดับ"),
        ("ข้ามโมเดลภาษาขนาดใหญ่ 3 โมเดล", "ข้ามโมเดลภาษาขนาดใหญ่ 2 โมเดล")
    ],
    "md_report/THESIS_FULL_MASTER.md": [
        ("L2 ใช้ Qwen2.5 7B ผ่าน Ollama", "L2 ใช้ Typhoon 2 8B และ Gemma 3 4B ผ่าน Ollama"),
        ("ได้แก่ GPT (OpenAI), LLaMA (Meta), และ Qwen (Alibaba)", "ได้แก่ GPT (OpenAI), LLaMA (Meta), และ Gemma (Google)"),
        ("ระบบ H2L เลือกใช้ **Qwen2.5 (7B parameters)**", "ระบบ H2L เลือกใช้ **Typhoon 2 (8B parameters)** และ **Gemma 3 (4B parameters)**"),
        ("(`Qwen2.5-7B`, `Typhoon2-8B`, `Typhoon-Gemma3-4B`)", "(`Typhoon2-8B`, `Typhoon-Gemma3-4B`)"),
        ("14.37, 22.25 และ 20.85 วินาทีสำหรับ Qwen, Typhoon 8B และ Typhoon-Gemma3 ตามลำดับ", "15.8 และ 26.5 วินาทีสำหรับ Gemma 3 และ Typhoon 8B ตามลำดับ"),
        ("ข้ามโมเดลภาษาขนาดใหญ่ 3 โมเดล", "ข้ามโมเดลภาษาขนาดใหญ่ 2 โมเดล")
    ]
}

for file_path, replacements in files_replacements.items():
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        for old, new in replacements:
            content = content.replace(old, new)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Updated {file_path}")
    except FileNotFoundError:
        print(f"File not found: {file_path}")

