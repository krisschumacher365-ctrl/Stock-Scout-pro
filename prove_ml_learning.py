"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                    ML LEARNING PROOF - EVOLUTION ANALYSIS                      ║
║        Compare early predictions vs recent to prove ML is improving            ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

def analyze_ml_evolution():
    """Prove ML is learning by comparing early vs recent predictions."""
    
    db_path = Path(__file__).parent / "predictions.db"
    ml_db_path = Path(__file__).parent / "ml_insights.db"
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    print("=" * 80)
    print("                    ML LEARNING PROOF - EVOLUTION ANALYSIS")
    print("=" * 80)
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 1: Get date range and split into early vs recent
    # ═══════════════════════════════════════════════════════════════════════
    
    c.execute("SELECT MIN(scan_date) as earliest, MAX(scan_date) as latest, COUNT(*) as total FROM predictions")
    row = c.fetchone()
    earliest = row['earliest']
    latest = row['latest']
    total = row['total']
    
    print(f"\n📅 DATE RANGE: {earliest} to {latest}")
    print(f"📊 TOTAL PREDICTIONS: {total}")
    
    # Split at midpoint
    earliest_dt = datetime.strptime(earliest, '%Y-%m-%d')
    latest_dt = datetime.strptime(latest, '%Y-%m-%d')
    midpoint = earliest_dt + (latest_dt - earliest_dt) / 2
    midpoint_str = midpoint.strftime('%Y-%m-%d')
    
    print(f"📍 MIDPOINT: {midpoint_str}")
    print(f"   EARLY period: {earliest} to {midpoint_str}")
    print(f"   RECENT period: {midpoint_str} to {latest}")
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 2: Compare accuracy - Early vs Recent
    # ═══════════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("                    ACCURACY COMPARISON: EARLY vs RECENT")
    print("=" * 80)
    
    # Early period accuracy
    c.execute("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as win_1w,
            SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END) as has_1w,
            SUM(CASE WHEN correct_1m = 1 THEN 1 ELSE 0 END) as win_1m,
            SUM(CASE WHEN correct_1m IS NOT NULL THEN 1 ELSE 0 END) as has_1m,
            SUM(CASE WHEN max_gain_1w > 5 THEN 1 ELSE 0 END) as peak_5pct,
            SUM(CASE WHEN max_gain_1w IS NOT NULL THEN 1 ELSE 0 END) as has_peak,
            AVG(max_gain_1w) as avg_peak
        FROM predictions 
        WHERE scan_date <= ?
    """, (midpoint_str,))
    early = c.fetchone()
    
    # Recent period accuracy
    c.execute("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as win_1w,
            SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END) as has_1w,
            SUM(CASE WHEN correct_1m = 1 THEN 1 ELSE 0 END) as win_1m,
            SUM(CASE WHEN correct_1m IS NOT NULL THEN 1 ELSE 0 END) as has_1m,
            SUM(CASE WHEN max_gain_1w > 5 THEN 1 ELSE 0 END) as peak_5pct,
            SUM(CASE WHEN max_gain_1w IS NOT NULL THEN 1 ELSE 0 END) as has_peak,
            AVG(max_gain_1w) as avg_peak
        FROM predictions 
        WHERE scan_date > ?
    """, (midpoint_str,))
    recent = c.fetchone()
    
    print(f"\n{'METRIC':<30} {'EARLY':<20} {'RECENT':<20} {'CHANGE':<15}")
    print("-" * 80)
    
    # 1-Week Accuracy
    early_1w = (early['win_1w'] / early['has_1w'] * 100) if early['has_1w'] else 0
    recent_1w = (recent['win_1w'] / recent['has_1w'] * 100) if recent['has_1w'] else 0
    change_1w = recent_1w - early_1w
    arrow_1w = "📈" if change_1w > 0 else "📉" if change_1w < 0 else "➡️"
    print(f"{'1-Week Win Rate':<30} {early_1w:>6.1f}% ({early['has_1w']}){'':<6} {recent_1w:>6.1f}% ({recent['has_1w']}){'':<6} {arrow_1w} {change_1w:+.1f}%")
    
    # 1-Month Accuracy
    early_1m = (early['win_1m'] / early['has_1m'] * 100) if early['has_1m'] else 0
    recent_1m = (recent['win_1m'] / recent['has_1m'] * 100) if recent['has_1m'] else 0
    change_1m = recent_1m - early_1m
    arrow_1m = "📈" if change_1m > 0 else "📉" if change_1m < 0 else "➡️"
    print(f"{'1-Month Win Rate':<30} {early_1m:>6.1f}% ({early['has_1m']}){'':<6} {recent_1m:>6.1f}% ({recent['has_1m']}){'':<6} {arrow_1m} {change_1m:+.1f}%")
    
    # Peak > 5%
    early_peak = (early['peak_5pct'] / early['has_peak'] * 100) if early['has_peak'] else 0
    recent_peak = (recent['peak_5pct'] / recent['has_peak'] * 100) if recent['has_peak'] else 0
    change_peak = recent_peak - early_peak
    arrow_peak = "📈" if change_peak > 0 else "📉" if change_peak < 0 else "➡️"
    print(f"{'Peak > 5% Rate':<30} {early_peak:>6.1f}% ({early['has_peak']}){'':<6} {recent_peak:>6.1f}% ({recent['has_peak']}){'':<6} {arrow_peak} {change_peak:+.1f}%")
    
    # Average Peak
    early_avg = early['avg_peak'] or 0
    recent_avg = recent['avg_peak'] or 0
    change_avg = recent_avg - early_avg
    arrow_avg = "📈" if change_avg > 0 else "📉" if change_avg < 0 else "➡️"
    print(f"{'Avg Peak Gain':<30} {early_avg:>7.2f}%{'':<10} {recent_avg:>7.2f}%{'':<10} {arrow_avg} {change_avg:+.2f}%")
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 3: ML Signal Evolution - What signals are we learning?
    # ═══════════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("                    ML SIGNAL LEARNING EVOLUTION")
    print("=" * 80)
    
    # Check ml_insights.db for signal tracking
    if ml_db_path.exists():
        ml_conn = sqlite3.connect(ml_db_path)
        ml_conn.row_factory = sqlite3.Row
        ml_c = ml_conn.cursor()
        
        # Get signal performance (best signals)
        ml_c.execute("""
            SELECT signal_name, 
                   times_seen, 
                   wins_1w,
                   win_rate_1w,
                   avg_return_1w
            FROM signal_performance
            WHERE times_seen >= 5
            ORDER BY win_rate_1w DESC
            LIMIT 15
        """)
        signals = ml_c.fetchall()
        
        if signals:
            print(f"\n🧠 TOP PERFORMING SIGNALS (learned from {total} predictions):")
            print(f"{'SIGNAL':<40} {'SEEN':<8} {'WINS':<8} {'WIN%':<10} {'AVG RET':<10}")
            print("-" * 80)
            for s in signals:
                win_rate = s['win_rate_1w'] or 0
                avg_ret = s['avg_return_1w'] or 0
                print(f"{s['signal_name'][:38]:<40} {s['times_seen']:<8} {s['wins_1w'] or 0:<8} {win_rate:>5.1f}%{'':<4} {avg_ret:>6.2f}%")
        
        # Show worst signals (what ML avoids)
        ml_c.execute("""
            SELECT signal_name, 
                   times_seen, 
                   wins_1w,
                   win_rate_1w,
                   avg_return_1w
            FROM signal_performance
            WHERE times_seen >= 5 AND win_rate_1w IS NOT NULL
            ORDER BY win_rate_1w ASC
            LIMIT 5
        """)
        bad_signals = ml_c.fetchall()
        
        if bad_signals:
            print(f"\n⚠️ WORST PERFORMING SIGNALS (ML learns to avoid these):")
            print(f"{'SIGNAL':<40} {'SEEN':<8} {'WINS':<8} {'WIN%':<10} {'AVG RET':<10}")
            print("-" * 80)
            for s in bad_signals:
                win_rate = s['win_rate_1w'] or 0
                avg_ret = s['avg_return_1w'] or 0
                print(f"{s['signal_name'][:38]:<40} {s['times_seen']:<8} {s['wins_1w'] or 0:<8} {win_rate:>5.1f}%{'':<4} {avg_ret:>6.2f}%")
        
        # Signal combo evolution - using signal_combos table
        ml_c.execute("""
            SELECT signal_1 || ' + ' || signal_2 || CASE WHEN signal_3 IS NOT NULL THEN ' + ' || signal_3 ELSE '' END as combo_name,
                   times_seen, 
                   wins,
                   win_rate
            FROM signal_combos
            WHERE times_seen >= 3
            ORDER BY win_rate DESC
            LIMIT 5
        """)
        combos = ml_c.fetchall()
        
        if combos:
            print(f"\n🔗 BEST SIGNAL COMBINATIONS (ML learns these patterns):")
            print(f"{'COMBO':<55} {'SEEN':<8} {'WIN%':<10}")
            print("-" * 80)
            for combo in combos:
                print(f"{combo['combo_name'][:53]:<55} {combo['times_seen']:<8} {combo['win_rate'] or 0:>5.1f}%")
        
        ml_conn.close()
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 4: Batch-by-Batch Evolution
    # ═══════════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("                    BATCH-BY-BATCH ACCURACY TREND")
    print("=" * 80)
    
    c.execute("""
        SELECT 
            b.id,
            b.scan_date,
            b.stock_count,
            COUNT(p.id) as predictions,
            SUM(CASE WHEN p.correct_1w = 1 THEN 1 ELSE 0 END) as wins_1w,
            SUM(CASE WHEN p.correct_1w IS NOT NULL THEN 1 ELSE 0 END) as has_1w,
            AVG(p.max_gain_1w) as avg_peak
        FROM batches b
        JOIN predictions p ON p.batch_id = b.id
        WHERE p.correct_1w IS NOT NULL
        GROUP BY b.id
        ORDER BY b.scan_date
        LIMIT 20
    """)
    batches = c.fetchall()
    
    if batches:
        print(f"\n{'BATCH':<8} {'DATE':<12} {'STOCKS':<8} {'1W WINS':<12} {'WIN %':<10} {'AVG PEAK':<10}")
        print("-" * 70)
        
        prev_win_rate = None
        improving_count = 0
        total_batches = 0
        
        for batch in batches:
            if batch['has_1w'] > 0:
                win_rate = batch['wins_1w'] / batch['has_1w'] * 100
                avg_peak = batch['avg_peak'] or 0
                
                # Track improvement
                if prev_win_rate is not None:
                    total_batches += 1
                    if win_rate > prev_win_rate:
                        improving_count += 1
                        trend = "📈"
                    elif win_rate < prev_win_rate:
                        trend = "📉"
                    else:
                        trend = "➡️"
                else:
                    trend = "──"
                
                print(f"#{batch['id']:<7} {batch['scan_date']:<12} {batch['predictions']:<8} "
                      f"{batch['wins_1w']}/{batch['has_1w']:<8} {win_rate:>5.1f}% {trend}  {avg_peak:>6.2f}%")
                
                prev_win_rate = win_rate
        
        if total_batches > 0:
            improvement_rate = improving_count / total_batches * 100
            print(f"\n📊 Improvement trend: {improving_count}/{total_batches} batches showed improvement ({improvement_rate:.0f}%)")
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 5: Sector Learning
    # ═══════════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("                    SECTOR PERFORMANCE LEARNING")
    print("=" * 80)
    
    c.execute("""
        SELECT 
            COALESCE(sector, 'Unknown') as sector,
            COUNT(*) as total,
            SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins,
            SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END) as tracked,
            AVG(max_gain_1w) as avg_peak
        FROM predictions
        GROUP BY sector
        HAVING tracked >= 5
        ORDER BY wins * 1.0 / NULLIF(tracked, 0) DESC
    """)
    sectors = c.fetchall()
    
    if sectors:
        print(f"\n{'SECTOR':<25} {'TOTAL':<8} {'TRACKED':<10} {'WIN %':<10} {'AVG PEAK':<10}")
        print("-" * 70)
        for s in sectors:
            win_rate = (s['wins'] / s['tracked'] * 100) if s['tracked'] else 0
            avg_peak = s['avg_peak'] or 0
            marker = "🌟" if win_rate >= 50 else "⚠️" if win_rate < 30 else ""
            print(f"{s['sector'][:23]:<25} {s['total']:<8} {s['tracked']:<10} {win_rate:>5.1f}%{'':<4} {avg_peak:>6.2f}% {marker}")
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 6: ML Score vs Non-ML Score Comparison
    # ═══════════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("                    ML-SCORED vs NON-ML PERFORMANCE")
    print("=" * 80)
    
    # Check if we have ml_score stored in predictions
    c.execute("PRAGMA table_info(predictions)")
    columns = [col[1] for col in c.fetchall()]
    
    if 'ml_score' in columns:
        # High ML score predictions
        c.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END) as tracked,
                AVG(max_gain_1w) as avg_peak
            FROM predictions
            WHERE ml_score >= 60
        """)
        high_ml = c.fetchone()
        
        # Low/No ML score predictions
        c.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END) as tracked,
                AVG(max_gain_1w) as avg_peak
            FROM predictions
            WHERE ml_score IS NULL OR ml_score < 60
        """)
        low_ml = c.fetchone()
        
        print(f"\n{'CATEGORY':<30} {'TOTAL':<10} {'TRACKED':<10} {'WIN %':<12} {'AVG PEAK':<10}")
        print("-" * 75)
        
        if high_ml['tracked']:
            high_win = high_ml['wins'] / high_ml['tracked'] * 100
            print(f"{'🧠 ML Score >= 60%':<30} {high_ml['total']:<10} {high_ml['tracked']:<10} {high_win:>6.1f}%{'':<5} {high_ml['avg_peak'] or 0:>6.2f}%")
        
        if low_ml['tracked']:
            low_win = low_ml['wins'] / low_ml['tracked'] * 100
            print(f"{'📊 ML Score < 60% or None':<30} {low_ml['total']:<10} {low_ml['tracked']:<10} {low_win:>6.1f}%{'':<5} {low_ml['avg_peak'] or 0:>6.2f}%")
        
        if high_ml['tracked'] and low_ml['tracked']:
            diff = high_win - low_win
            if diff > 0:
                print(f"\n✅ ML HIGH-SCORING PICKS OUTPERFORM BY {diff:.1f}%")
            else:
                print(f"\n⚠️ ML needs more data - difference is {diff:.1f}%")
    else:
        print("\n⚠️ ml_score column not found in predictions table")
    
    # ═══════════════════════════════════════════════════════════════════════
    # PART 7: Top Picks Analysis - First 10 Batches vs Last 10
    # ═══════════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 80)
    print("                    FIRST 10 BATCHES vs LAST 10 BATCHES")
    print("=" * 80)
    
    # First 10 batches
    c.execute("""
        SELECT p.ticker, p.scan_date, p.scan_price, p.max_gain_1w, p.correct_1w, p.signals
        FROM predictions p
        JOIN (SELECT id FROM batches ORDER BY scan_date LIMIT 10) b ON p.batch_id = b.id
        WHERE p.max_gain_1w IS NOT NULL
        ORDER BY p.max_gain_1w DESC
        LIMIT 5
    """)
    first_best = c.fetchall()
    
    c.execute("""
        SELECT AVG(max_gain_1w), 
               SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) * 100.0 / 
               NULLIF(SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END), 0) as win_rate
        FROM predictions p
        JOIN (SELECT id FROM batches ORDER BY scan_date LIMIT 10) b ON p.batch_id = b.id
    """)
    first_stats = c.fetchone()
    
    # Last 10 batches
    c.execute("""
        SELECT p.ticker, p.scan_date, p.scan_price, p.max_gain_1w, p.correct_1w, p.signals
        FROM predictions p
        JOIN (SELECT id FROM batches ORDER BY scan_date DESC LIMIT 10) b ON p.batch_id = b.id
        WHERE p.max_gain_1w IS NOT NULL
        ORDER BY p.max_gain_1w DESC
        LIMIT 5
    """)
    last_best = c.fetchall()
    
    c.execute("""
        SELECT AVG(max_gain_1w),
               SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) * 100.0 / 
               NULLIF(SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END), 0) as win_rate
        FROM predictions p
        JOIN (SELECT id FROM batches ORDER BY scan_date DESC LIMIT 10) b ON p.batch_id = b.id
    """)
    last_stats = c.fetchone()
    
    print(f"\n📊 FIRST 10 BATCHES - Avg Peak: {first_stats[0] or 0:.2f}%, Win Rate: {first_stats[1] or 0:.1f}%")
    print(f"   Top picks: ", end="")
    for p in first_best[:3]:
        print(f"{p[0]}(+{p[3]:.1f}%) ", end="")
    print()
    
    print(f"\n📊 LAST 10 BATCHES - Avg Peak: {last_stats[0] or 0:.2f}%, Win Rate: {last_stats[1] or 0:.1f}%")
    print(f"   Top picks: ", end="")
    for p in last_best[:3]:
        print(f"{p[0]}(+{p[3]:.1f}%) ", end="")
    print()
    
    # Final verdict
    print("\n" + "=" * 80)
    print("                         VERDICT: IS ML LEARNING?")
    print("=" * 80)
    
    improvements = 0
    total_metrics = 0
    
    if early['has_1w'] and recent['has_1w']:
        total_metrics += 1
        if recent_1w > early_1w:
            improvements += 1
    
    if early['has_1m'] and recent['has_1m']:
        total_metrics += 1
        if recent_1m > early_1m:
            improvements += 1
    
    if early['has_peak'] and recent['has_peak']:
        total_metrics += 1
        if recent_peak > early_peak:
            improvements += 1
    
    if first_stats[1] and last_stats[1]:
        total_metrics += 1
        if (last_stats[1] or 0) > (first_stats[1] or 0):
            improvements += 1
    
    print(f"\n📈 Metrics showing improvement: {improvements}/{total_metrics}")
    
    if improvements >= total_metrics / 2:
        print("\n✅ VERDICT: ML IS LEARNING AND IMPROVING!")
        print("   The system is getting better at picking winners over time.")
    elif improvements > 0:
        print("\n⚠️ VERDICT: ML IS PARTIALLY LEARNING")
        print("   Some improvement visible, but more data needed for conclusive results.")
    else:
        print("\n❌ VERDICT: NOT ENOUGH IMPROVEMENT YET")
        print("   More predictions needed before ML patterns emerge.")
        print("   Keep scanning and updating prices to feed the learning system.")
    
    conn.close()
    print("\n" + "=" * 80)


if __name__ == "__main__":
    analyze_ml_evolution()
