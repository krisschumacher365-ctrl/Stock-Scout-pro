"""Check ML learning status and data flow"""
import sqlite3
from pathlib import Path

# Check ML Insights DB
print("=== ML INSIGHTS DATABASE ===")
ml_db = Path("ml_insights.db")
if ml_db.exists():
    conn = sqlite3.connect(ml_db)
    c = conn.cursor()
    
    # List tables
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall()]
    print(f"Tables: {tables}")
    
    # Check signal_performance
    if 'signal_performance' in tables:
        c.execute("PRAGMA table_info(signal_performance)")
        cols = [col[1] for col in c.fetchall()]
        print(f"signal_performance columns: {cols}")
        
        c.execute("SELECT * FROM signal_performance ORDER BY times_seen DESC")
        print("\nSignal Performance (what ML has learned):")
        for row in c.fetchall():
            print(f"  {row}")
    
    conn.close()
else:
    print("ml_insights.db not found!")

# Check Predictions DB
print("\n=== PREDICTIONS DATABASE ===")
pred_db = Path("predictions.db")
if pred_db.exists():
    conn = sqlite3.connect(pred_db)
    c = conn.cursor()
    
    # List tables
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall()]
    print(f"Tables: {tables}")
    
    # Count predictions
    c.execute("SELECT COUNT(*) FROM predictions")
    total = c.fetchone()[0]
    print(f"\nTotal predictions: {total}")
    
    # Check how many have been evaluated
    c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1w IS NOT NULL")
    eval_1w = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1m IS NOT NULL")
    eval_1m = c.fetchone()[0]
    
    print(f"Evaluated (1 week): {eval_1w}")
    print(f"Evaluated (1 month): {eval_1m}")
    
    # Check ML scores stored
    c.execute("SELECT COUNT(*) FROM predictions WHERE ml_score IS NOT NULL")
    with_ml = c.fetchone()[0]
    print(f"Predictions with ML scores: {with_ml}")
    
    # Sample recent predictions with outcomes
    print("\nSample predictions with outcomes:")
    c.execute("""
        SELECT ticker, scan_date, correct_1w, correct_1m, ml_score 
        FROM predictions 
        WHERE correct_1w IS NOT NULL 
        ORDER BY scan_date DESC LIMIT 10
    """)
    for row in c.fetchall():
        ml = f"ML:{row[4]:.0f}" if row[4] else "No ML"
        w1 = "✅" if row[2] == 1 else "❌" if row[2] == 0 else "⏳"
        m1 = "✅" if row[3] == 1 else "❌" if row[3] == 0 else "⏳"
        print(f"  {row[0]} ({row[1]}): 1W={w1} 1M={m1} | {ml}")
    
    conn.close()
else:
    print("predictions.db not found!")
