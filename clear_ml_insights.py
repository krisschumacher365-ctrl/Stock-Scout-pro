import sqlite3
conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()
c.execute("DELETE FROM signal_performance WHERE signal_name LIKE '%52%'")
c.execute("DELETE FROM signal_combos WHERE combo_key LIKE '%52%'")
conn.commit()
print('ml_insights.db cleared of 52-week high data')
conn.close()
