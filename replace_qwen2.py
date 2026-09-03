import re

files_replacements = {
    "md_report/thesis_full_ch5_conclusion.md": [
        ("สำหรับ Qwen, Typhoon 8B", "สำหรับ Gemma 3, Typhoon 8B")
    ],
    "md_report/THESIS_FULL_MASTER.md": [
        ("สำหรับ Qwen, Typhoon 8B", "สำหรับ Gemma 3, Typhoon 8B"),
        ("ผลหลักต่อไปนี้ใช้ Qwen 2.5 7B รอบเดียว", "ผลหลักต่อไปนี้ใช้ Typhoon 2 8B และ Gemma 3 4B"),
        ("Qwen 2.5 7B", "Typhoon 2 8B"), # Change the table headers to just say Typhoon 2 8B. It's an old draft anyway.
        ("Qwen บน adversarial slice", "Typhoon บน adversarial slice")
    ],
    "md_report/thesis_ch4_verified_20260807.md": [
        ("Qwen 2.5 7B", "Typhoon 2 8B"),
        ("Qwen บน adversarial slice", "Typhoon บน adversarial slice")
    ],
    "md_report/thesis_full_ch4_results.md": [
        ("Qwen 2.5 7B", "Typhoon 2 8B"),
        ("Qwen บน adversarial slice", "Typhoon บน adversarial slice")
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

