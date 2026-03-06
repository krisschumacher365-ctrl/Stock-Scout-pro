#!/usr/bin/env python3
"""
Headless ML Pipeline - Runs ML import, price update, and analysis without GUI.

Usage:
    python headless_ml_pipeline.py              # Full pipeline
    python headless_ml_pipeline.py --import     # Import only
    python headless_ml_pipeline.py --analyze    # Analyze only
"""

import sys
import io
import sqlite3
import argparse
from datetime import datetime
from pathlib import Path

# Fix Windows encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

LOG_DIR = Path(__file__).parent / "automation_logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "ml_pipeline.log"


def log(msg):
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")


def run_pipeline(import_only=False, analyze_only=False):
    print()
    print("=" * 60)
    print("         HEADLESS ML PIPELINE")
    print(f"         Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()

    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from ml_analyzer import MLAnalyzer
        analyzer = MLAnalyzer()
    except Exception as e:
        log(f"[ERR] Failed to load MLAnalyzer: {e}")
        sys.exit(1)

    if not analyze_only:
        # Step 1: Import batch results (from batch_results/ JSON files)
        log("Step 1: Importing batch results...")
        try:
            result = analyzer.import_batch_results()
            if isinstance(result, dict):
                imported = result.get('imported', 0)
                log(f"  Imported {imported} new predictions from batch files")
            else:
                log(f"  Import result: {result}")
        except Exception as e:
            log(f"  [ERR] Batch import failed: {e}")

        # Step 2: Import tracker predictions (from predictions.db)
        log("Step 2: Importing tracker predictions...")
        try:
            result = analyzer.import_tracker_predictions()
            if isinstance(result, dict):
                imported = result.get('imported', 0)
                log(f"  Imported {imported} tracker predictions")
            else:
                log(f"  Tracker import result: {result}")
        except Exception as e:
            log(f"  [ERR] Tracker import failed: {e}")

        # Step 3: Update prices for imported predictions
        log("Step 3: Updating prices for ML predictions...")
        try:
            result = analyzer.update_imported_prices()
            if isinstance(result, dict):
                updated = result.get('updated', 0)
                errors = result.get('errors', 0)
                log(f"  Updated {updated} prices ({errors} errors)")
            else:
                log(f"  Price update result: {result}")
        except Exception as e:
            log(f"  [ERR] Price update failed: {e}")

    if import_only:
        log("Import-only mode - skipping analysis")
        return

    # Step 4: Generate insights report (signals, patterns, weights)
    log("Step 4: Analyzing signals and generating insights...")
    try:
        report = analyzer.generate_insights_report()
        if isinstance(report, dict):
            predictions = analyzer.get_predictions_with_outcomes()
            patterns = report.get('patterns', [])
            pattern_count = len(patterns) if isinstance(patterns, list) else 0
            news_learnings = report.get('news_learnings', 0)
            weight_suggestions = report.get('weight_suggestions', {})

            log(f"  Predictions with outcomes: {len(predictions)}")
            log(f"  Patterns found: {pattern_count}")
            if news_learnings > 0:
                log(f"  News scorer learned from {news_learnings} outcomes")

            # Show top weight suggestions
            if isinstance(weight_suggestions, dict) and weight_suggestions:
                log("  Signal weight suggestions:")
                sorted_weights = sorted(weight_suggestions.items(),
                                        key=lambda x: x[1].get('suggested_weight', 0),
                                        reverse=True)
                for signal, data in sorted_weights[:5]:
                    suggested = data.get('suggested_weight', 0)
                    win_rate = data.get('win_rate', 0)
                    log(f"    {signal}: weight={suggested:.1f}, win_rate={win_rate:.0%}")
        else:
            log(f"  Report result: {report}")
    except Exception as e:
        log(f"  [ERR] Analysis failed: {e}")

    # Quick stats
    try:
        db_path = Path(__file__).parent / "ml_insights.db"
        conn = sqlite3.connect(str(db_path))
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM imported_predictions")
        total = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM imported_predictions WHERE is_win IS NOT NULL")
        with_outcome = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM imported_predictions WHERE is_win = 1")
        wins = c.fetchone()[0]
        conn.close()
        win_rate = (wins / with_outcome * 100) if with_outcome > 0 else 0
        log(f"\nML Stats: {total} total, {with_outcome} with outcomes, {win_rate:.1f}% win rate")
    except Exception:
        pass

    log("ML pipeline complete")


def main():
    parser = argparse.ArgumentParser(description="Headless ML Pipeline")
    parser.add_argument('--import', dest='import_only', action='store_true',
                        help='Import only, skip analysis')
    parser.add_argument('--analyze', dest='analyze_only', action='store_true',
                        help='Analyze only, skip import')
    args = parser.parse_args()

    run_pipeline(import_only=args.import_only, analyze_only=args.analyze_only)


if __name__ == "__main__":
    main()
