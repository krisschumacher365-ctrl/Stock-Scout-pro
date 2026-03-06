"""One-time script to backfill scan_type for existing records"""
import sqlite3

conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()

# Backfill scan_type based on source_file patterns
print("Backfilling scan_type...")

# Pre-breakout scans
c.execute("UPDATE imported_predictions SET scan_type = 'prebreakout' WHERE source_file LIKE '%prebreakout%'")
print(f"  prebreakout: {c.rowcount} records updated")

# Batch scans (legacy)
c.execute("UPDATE imported_predictions SET scan_type = 'batch' WHERE source_file LIKE 'batch_%'")
print(f"  batch: {c.rowcount} records updated")

# Tracker scans
c.execute("UPDATE imported_predictions SET scan_type = 'scan' WHERE source_file = 'tracker'")
print(f"  scan: {c.rowcount} records updated")

conn.commit()

# Show summary
c.execute("SELECT scan_type, COUNT(*) FROM imported_predictions GROUP BY scan_type")
print("\nScan Type Summary:")
for row in c.fetchall():
    print(f"  {row[0] or 'unknown'}: {row[1]} records")

conn.close()
print("\nDone!")
