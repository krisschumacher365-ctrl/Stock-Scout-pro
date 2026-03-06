# -*- coding: utf-8 -*-
"""Remove emojis from source files"""
import sys

files = ['performance_tracker.py', 'run_batch_scan.py', 'early_growth_detector.py']

replacements = {
    '\U0001f50d': '[SEARCH]',  # 🔍
    '\u2713': '[OK]',          # ✓
    '\u2717': '[X]',           # ✗
    '\U0001f4ca': '[REPORT]',  # 📊
    '\U0001f4a1': '[TIP]',     # 💡
    '\u26a0\ufe0f': '[WARN]',  # ⚠️
    '\u26a0': '[WARN]',        # ⚠
    '\U0001f4c8': '[TREND]',   # 📈
    '\U0001f4cb': '[LIST]',    # 📋
    '\u274c': '[ERROR]',       # ❌
    '\U0001f4e6': '[BOX]',     # 📦
    '\U0001f33f': '[GROWTH]',  # 🌱
    '\U0001f3c6': '[TROPHY]',  # 🏆
    '\U0001f4c9': '[DOWN]',    # 📉
    '\U0001f4c4': '[FILE]',    # 📄
}

for filename in files:
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        
        for emoji, text in replacements.items():
            content = content.replace(emoji, text)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f'[OK] {filename}')
    except Exception as e:
        print(f'[ERROR] {filename}: {e}', file=sys.stderr)

print('\nAll files processed!')
