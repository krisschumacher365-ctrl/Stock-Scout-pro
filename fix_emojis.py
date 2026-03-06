"""Remove emojis from Python files to fix Windows encoding issues"""

import re

files_to_fix = [
    'performance_tracker.py',
    'run_batch_scan.py',
    'early_growth_detector.py'
]

emoji_replacements = {
    '🔍': '[SEARCH]',
    '✓': '[OK]',
    '✗': '[X]',
    '📊': '[REPORT]',
    '💡': '[TIP]',
    '⚠️': '[WARN]',
    '⚠': '[WARN]',
    '📈': '[TREND]',
    '📋': '[LIST]',
    '🎯': '[TARGET]',
    '💰': '[MONEY]',
    '⭐': '[STAR]',
    '🚀': '[ROCKET]',
}

for filename in files_to_fix:
    print(f"Fixing {filename}...")
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_len = len(content)
        
        for emoji, replacement in emoji_replacements.items():
            content = content.replace(emoji, replacement)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"  [OK] Fixed {filename} ({original_len} -> {len(content)} chars)")
    
    except Exception as e:
        print(f"  [X] Error fixing {filename}: {e}")

print("\nDone!")
