"""Clear predictions with buggy Near 52-Week High signal"""
import sqlite3

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

# First backup count
c.execute("SELECT COUNT(*) FROM predictions WHERE signals LIKE '%52%'")
count = c.fetchone()[0]
print(f'Deleting {count} predictions with buggy Near 52-Week High signal...')

# Delete them
c.execute("DELETE FROM predictions WHERE signals LIKE '%52%'")
conn.commit()

# Verify
c.execute('SELECT COUNT(*) FROM predictions')
remaining = c.fetchone()[0]
print(f'Deleted! Remaining predictions: {remaining}')

# Also clear from ml_insights if it exists
try:
    c.execute("DELETE FROM signal_performance WHERE signal_name LIKE '%52%'")
    c.execute("DELETE FROM signal_combos WHERE combo_key LIKE '%52%'")
    conn.commit()
    print('Also cleared from ml_insights tables')
except:
    pass

conn.close()
print('Done! ML will learn the correct 52-week high pattern from new scans.')
