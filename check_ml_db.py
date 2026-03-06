"""
Check ML Database - Verify calculations are working properly
"""

import sqlite3
from pathlib import Path

def check_ml_database():
    db_path = Path(__file__).parent / 'ml_insights.db'
    
    if not db_path.exists():
        print('ERROR: ml_insights.db does not exist!')
        return
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # List all tables
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in c.fetchall()]
    print(f'Tables in ml_insights.db: {tables}')
    print()
    
    # Check signal_performance
    if 'signal_performance' in tables:
        c.execute('SELECT COUNT(*) FROM signal_performance')
        count = c.fetchone()[0]
        print(f'signal_performance: {count} signals tracked')
        
        c.execute('SELECT signal_name, times_seen, win_rate_1w, avg_return_1w FROM signal_performance ORDER BY times_seen DESC LIMIT 10')
        print('Top 10 signals by times_seen:')
        for row in c.fetchall():
            wr = f'{row[2]:.1f}%' if row[2] else 'N/A'
            ar = f'{row[3]:.1f}%' if row[3] else 'N/A'
            print(f'  {row[0]}: seen {row[1]}x, win_rate={wr}, avg_return={ar}')
    
    print()
    
    # Check signal_combos
    if 'signal_combos' in tables:
        c.execute('SELECT COUNT(*) FROM signal_combos')
        count = c.fetchone()[0]
        print(f'signal_combos: {count} combinations tracked')
        
        c.execute('SELECT combo_key, times_seen, win_rate, avg_return FROM signal_combos WHERE times_seen >= 5 ORDER BY win_rate DESC LIMIT 5')
        print('Top 5 winning combos (n>=5):')
        for row in c.fetchall():
            print(f'  {row[0]}: {row[2]:.1f}% win (n={row[1]})')
    
    print()
    
    # Check technical_factor_performance
    if 'technical_factor_performance' in tables:
        c.execute('SELECT COUNT(*) FROM technical_factor_performance')
        count = c.fetchone()[0]
        print(f'technical_factor_performance: {count} factors tracked')
        
        c.execute('SELECT factor_type, factor_bucket, times_seen, win_rate, avg_return FROM technical_factor_performance ORDER BY times_seen DESC LIMIT 10')
        print('Top 10 technical factors:')
        for row in c.fetchall():
            print(f'  {row[0]}|{row[1]}: {row[3]:.1f}% win, {row[4]:.1f}% return (n={row[2]})')
    
    print()
    
    # Check signal_timing
    if 'signal_timing' in tables:
        c.execute('SELECT COUNT(*) FROM signal_timing')
        count = c.fetchone()[0]
        print(f'signal_timing: {count} signals with timing data')
        
        c.execute('SELECT signal_name, times_analyzed, avg_days_to_5pct, pct_hit_5pct_in_7d FROM signal_timing ORDER BY times_analyzed DESC LIMIT 5')
        print('Top 5 signals with timing:')
        for row in c.fetchall():
            days = f'{row[2]:.1f}d' if row[2] else 'N/A'
            pct = f'{row[3]:.0f}%' if row[3] else 'N/A'
            print(f'  {row[0]}: avg {days} to +5%, {pct} hit in 7d (n={row[1]})')
    
    print()
    
    # Check for any news-related tables
    news_tables = [t for t in tables if 'news' in t.lower()]
    if news_tables:
        print(f'News-related tables: {news_tables}')
    else:
        print('No news-related tables yet')
    
    print()
    
    # Check prediction_tracker for data source
    tracker_db = Path(__file__).parent / 'prediction_tracker.db'
    if tracker_db.exists():
        conn2 = sqlite3.connect(tracker_db)
        c2 = conn2.cursor()
        c2.execute('SELECT COUNT(*) FROM predictions')
        pred_count = c2.fetchone()[0]
        c2.execute('SELECT COUNT(*) FROM predictions WHERE return_1w IS NOT NULL')
        tracked_count = c2.fetchone()[0]
        print(f'prediction_tracker.db: {pred_count} total predictions, {tracked_count} with 1-week returns')
        conn2.close()
    
    conn.close()
    print('\n✅ ML database check complete!')

if __name__ == '__main__':
    check_ml_database()
