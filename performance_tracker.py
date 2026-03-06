"""
Performance Tracking System
Logs predictions and validates against actual results
Helps the program learn what works and what doesn't
"""

import json
import yfinance as yf
from pathlib import Path
from datetime import datetime, timedelta
import config


class PerformanceTracker:
    """Tracks prediction accuracy and learns from results"""
    
    def __init__(self):
        self.log_dir = Path("performance_logs")
        self.log_dir.mkdir(exist_ok=True)
        self.predictions_file = self.log_dir / "predictions.json"
        self.results_file = self.log_dir / "validation_results.json"
        
        # Load existing predictions and results
        self.predictions = self._load_predictions()
        self.results = self._load_results()
    
    def _load_predictions(self):
        """Load existing predictions from file"""
        if self.predictions_file.exists():
            with open(self.predictions_file, 'r') as f:
                return json.load(f)
        return []
    
    def _save_predictions(self):
        """Save predictions to file"""
        with open(self.predictions_file, 'w') as f:
            json.dump(self.predictions, f, indent=2)
    
    def _load_results(self):
        """Load existing validation results"""
        if self.results_file.exists():
            with open(self.results_file, 'r') as f:
                return json.load(f)
        return []
    
    def _save_results(self):
        """Save validation results to file"""
        with open(self.results_file, 'w') as f:
            json.dump(self.results, f, indent=2)
    
    def log_prediction(self, stock_data, report_type='standard'):
        """
        Log a stock prediction for future validation
        
        Args:
            stock_data: Stock dict with prediction info
            report_type: 'standard' or 'early_growth'
        """
        prediction = {
            'ticker': stock_data['ticker'],
            'name': stock_data['name'],
            'prediction_date': datetime.now().isoformat(),
            'report_type': report_type,
            'initial_price': stock_data['current_price'],
            'predicted_return': stock_data.get('potential_return', '0%'),
            'predicted_timeframe': stock_data.get('timeframe', 'N/A'),
            'total_score': stock_data.get('total_score', 0),
            'fundamental_score': stock_data.get('fundamental_score', 0),
            'technical_score': stock_data.get('technical_score', 0),
            'momentum_score': stock_data.get('momentum_score', 0),
            'volume_score': stock_data.get('volume_score', 0),
            'early_growth_score': stock_data.get('early_growth_score', 0),
            'confidence': stock_data.get('confidence', 'N/A'),
            'rating': stock_data.get('rating', 'N/A'),
            'signals': stock_data.get('signals', []),
            'reasons': stock_data.get('reasons', [])[:5],  # Top 5 reasons
            'warnings': stock_data.get('warnings', [])[:3],  # Top 3 warnings
            'validated': False,
            'validation_results': {}
        }
        
        self.predictions.append(prediction)
        self._save_predictions()
        
        return prediction
    
    def log_batch_predictions(self, stocks, report_type='standard'):
        """Log all stocks from a report"""
        print(f"\n📝 Logging {len(stocks)} predictions for future validation...")
        
        for stock in stocks:
            self.log_prediction(stock, report_type)
        
        print(f"[OK] Predictions logged to {self.predictions_file}")
    
    def validate_predictions(self, days_old=1):
        """
        Validate predictions that are at least N days old
        
        Args:
            days_old: Minimum age of predictions to validate (default: 1 day)
        """
        print(f"\n[SEARCH] Validating predictions that are {days_old}+ days old...")
        print()
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        validated_count = 0
        
        for prediction in self.predictions:
            # Skip already validated
            if prediction.get('validated'):
                continue
            
            # Check if old enough
            pred_date = datetime.fromisoformat(prediction['prediction_date'])
            if pred_date > cutoff_date:
                continue
            
            # Validate this prediction
            result = self._validate_single_prediction(prediction)
            
            if result:
                prediction['validated'] = True
                prediction['validation_results'] = result
                self.results.append(result)
                validated_count += 1
                
                # Show result
                accuracy = "[OK]" if result['prediction_correct'] else "[X]"
                print(f"{accuracy} {prediction['ticker']}: Predicted {prediction['predicted_return']}, "
                      f"Actual {result['actual_return_1d']:.1f}% (1d), {result['actual_return_1w']:.1f}% (1w)")
        
        # Save updated data
        self._save_predictions()
        self._save_results()
        
        print()
        print(f"[OK] Validated {validated_count} predictions")
        
        return validated_count
    
    def _validate_single_prediction(self, prediction):
        """Validate a single prediction against actual performance"""
        ticker = prediction['ticker']
        pred_date = datetime.fromisoformat(prediction['prediction_date'])
        initial_price = prediction['initial_price']
        
        try:
            # Fetch historical data
            stock = yf.Ticker(ticker)
            
            # Get price data from prediction date to now
            end_date = datetime.now()
            hist = stock.history(start=pred_date, end=end_date)
            
            if hist.empty or len(hist) < 2:
                return None
            
            # Calculate actual returns at different timeframes
            actual_returns = {}
            
            # 1-day return
            if len(hist) >= 2:
                price_1d = hist['Close'].iloc[1]
                actual_returns['1d'] = ((price_1d - initial_price) / initial_price) * 100
            
            # 1-week return (5 trading days)
            if len(hist) >= 6:
                price_1w = hist['Close'].iloc[min(5, len(hist)-1)]
                actual_returns['1w'] = ((price_1w - initial_price) / initial_price) * 100
            
            # 1-month return (20 trading days)
            if len(hist) >= 21:
                price_1m = hist['Close'].iloc[min(20, len(hist)-1)]
                actual_returns['1m'] = ((price_1m - initial_price) / initial_price) * 100
            
            # Current return
            current_price = hist['Close'].iloc[-1]
            actual_returns['current'] = ((current_price - initial_price) / initial_price) * 100
            
            # Parse predicted return
            pred_return_str = prediction['predicted_return'].replace('%', '').replace('+', '')
            try:
                predicted_return = float(pred_return_str)
            except:
                predicted_return = 0
            
            # Determine if prediction was correct
            # Correct if actual return is positive when predicted positive
            prediction_correct = False
            if predicted_return > 0:
                # Check 1-week or current return (whichever is available)
                actual_check = actual_returns.get('1w', actual_returns.get('current', 0))
                prediction_correct = actual_check > 0
            
            # Calculate error
            actual_for_error = actual_returns.get('1w', actual_returns.get('current', 0))
            error = abs(predicted_return - actual_for_error)
            
            result = {
                'ticker': ticker,
                'prediction_date': prediction['prediction_date'],
                'validation_date': datetime.now().isoformat(),
                'report_type': prediction['report_type'],
                'initial_price': initial_price,
                'current_price': float(current_price),
                'predicted_return': predicted_return,
                'actual_return_1d': actual_returns.get('1d', 0),
                'actual_return_1w': actual_returns.get('1w', 0),
                'actual_return_1m': actual_returns.get('1m', 0),
                'actual_return_current': actual_returns['current'],
                'prediction_correct': prediction_correct,
                'error': error,
                'total_score': prediction['total_score'],
                'early_growth_score': prediction['early_growth_score'],
                'signals': prediction['signals'][:3],  # Keep top 3
                'reasons': prediction['reasons'][:3]
            }
            
            return result
            
        except Exception as e:
            print(f"[WARN] Error validating {ticker}: {e}")
            return None
    
    def generate_performance_report(self):
        """Generate comprehensive performance analysis"""
        
        if not self.results:
            print("[ERROR] No validation results available yet.")
            print("[TIP] Run validate_predictions() first after waiting 1+ days.")
            return None
        
        print("\n[REPORT] Generating performance report...")
        
        # Calculate overall metrics
        total_predictions = len(self.results)
        correct_predictions = sum(1 for r in self.results if r['prediction_correct'])
        accuracy = (correct_predictions / total_predictions) * 100 if total_predictions > 0 else 0
        
        # Calculate average returns
        avg_predicted = sum(r['predicted_return'] for r in self.results) / total_predictions
        avg_actual_1d = sum(r['actual_return_1d'] for r in self.results) / total_predictions
        avg_actual_1w = sum(r['actual_return_1w'] for r in self.results) / total_predictions
        avg_error = sum(r['error'] for r in self.results) / total_predictions
        
        # Split by report type
        standard_results = [r for r in self.results if r['report_type'] == 'standard']
        early_growth_results = [r for r in self.results if r['report_type'] == 'early_growth']
        
        # Generate report
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        report_file = self.log_dir / f"performance_report_{timestamp}.txt"
        
        report = []
        report.append("=" * 100)
        report.append(" " * 35 + "PERFORMANCE REPORT")
        report.append(" " * 30 + "Prediction Accuracy Analysis")
        report.append("=" * 100)
        report.append("")
        report.append(f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}")
        report.append(f"Total Predictions Validated: {total_predictions}")
        report.append("")
        report.append("=" * 100)
        report.append("")
        
        # Overall Performance
        report.append("[REPORT] OVERALL PERFORMANCE")
        report.append("─" * 100)
        report.append(f"Accuracy Rate: {accuracy:.1f}% ({correct_predictions}/{total_predictions} correct)")
        report.append(f"Average Predicted Return: {avg_predicted:.1f}%")
        report.append(f"Average Actual Return (1-day): {avg_actual_1d:.1f}%")
        report.append(f"Average Actual Return (1-week): {avg_actual_1w:.1f}%")
        report.append(f"Average Prediction Error: {avg_error:.1f}%")
        report.append("")
        
        # Performance by Report Type
        if standard_results:
            std_accuracy = (sum(1 for r in standard_results if r['prediction_correct']) / len(standard_results)) * 100
            report.append("[TREND] STANDARD REPORT PERFORMANCE")
            report.append("─" * 100)
            report.append(f"Predictions: {len(standard_results)}")
            report.append(f"Accuracy: {std_accuracy:.1f}%")
            report.append(f"Avg Actual Return (1w): {sum(r['actual_return_1w'] for r in standard_results) / len(standard_results):.1f}%")
            report.append("")
        
        if early_growth_results:
            eg_accuracy = (sum(1 for r in early_growth_results if r['prediction_correct']) / len(early_growth_results)) * 100
            report.append("🌱 EARLY GROWTH REPORT PERFORMANCE")
            report.append("─" * 100)
            report.append(f"Predictions: {len(early_growth_results)}")
            report.append(f"Accuracy: {eg_accuracy:.1f}%")
            report.append(f"Avg Actual Return (1w): {sum(r['actual_return_1w'] for r in early_growth_results) / len(early_growth_results):.1f}%")
            report.append("")
        
        # Best and Worst Predictions
        report.append("[TROPHY] BEST PREDICTIONS (Highest Actual Returns)")
        report.append("─" * 100)
        best = sorted(self.results, key=lambda x: x['actual_return_1w'], reverse=True)[:10]
        for i, r in enumerate(best, 1):
            report.append(f"{i}. {r['ticker']}: Predicted {r['predicted_return']:.1f}%, Actual {r['actual_return_1w']:.1f}% (1w)")
        report.append("")
        
        report.append("[DOWN] WORST PREDICTIONS (Lowest Actual Returns)")
        report.append("─" * 100)
        worst = sorted(self.results, key=lambda x: x['actual_return_1w'])[:10]
        for i, r in enumerate(worst, 1):
            report.append(f"{i}. {r['ticker']}: Predicted {r['predicted_return']:.1f}%, Actual {r['actual_return_1w']:.1f}% (1w)")
        report.append("")
        
        # Signal Analysis
        report.append("[SEARCH] SIGNAL EFFECTIVENESS")
        report.append("─" * 100)
        report.append("(Which signals correlate with successful predictions)")
        report.append("")
        
        # Analyze which signals appear most in correct predictions
        signal_stats = {}
        for result in self.results:
            if result['prediction_correct']:
                for signal in result['signals']:
                    signal_key = signal.split(':')[0] if ':' in signal else signal[:30]
                    signal_stats[signal_key] = signal_stats.get(signal_key, 0) + 1
        
        if signal_stats:
            top_signals = sorted(signal_stats.items(), key=lambda x: x[1], reverse=True)[:10]
            for signal, count in top_signals:
                report.append(f"[OK] {signal}: {count} correct predictions")
            report.append("")
        
        # Recommendations
        report.append("[TIP] RECOMMENDATIONS")
        report.append("─" * 100)
        
        if accuracy >= 70:
            report.append("[OK] Great performance! Current strategy is working well.")
        elif accuracy >= 50:
            report.append("• Moderate performance. Consider adjusting filters or waiting longer for predictions.")
        else:
            report.append("[WARN] Low accuracy. May need significant adjustments to prediction logic.")
        
        if avg_actual_1w > avg_predicted:
            report.append("[OK] Predictions are conservative - stocks performing better than expected.")
        elif avg_actual_1w < avg_predicted:
            report.append("[WARN] Predictions are optimistic - stocks underperforming expectations.")
        
        report.append("")
        report.append("=" * 100)
        report.append("[TIP] Use this data to adjust scoring weights and filters in config.py")
        report.append("=" * 100)
        
        # Write to file
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report))
        
        print(f"[OK] Performance report generated: {report_file}")
        
        # Print summary to console
        print()
        print("=" * 100)
        print(f"[REPORT] PERFORMANCE SUMMARY")
        print("=" * 100)
        print(f"Accuracy: {accuracy:.1f}% ({correct_predictions}/{total_predictions} correct)")
        print(f"Avg Predicted Return: {avg_predicted:.1f}%")
        print(f"Avg Actual Return (1-week): {avg_actual_1w:.1f}%")
        print(f"Avg Error: {avg_error:.1f}%")
        print()
        
        return report_file


def main():
    """Main entry point for validation and reporting"""
    print()
    print("=" * 100)
    print(" " * 35 + "PERFORMANCE TRACKER")
    print(" " * 30 + "Validate Predictions & Learn")
    print("=" * 100)
    print()
    
    tracker = PerformanceTracker()
    
    # Validate predictions
    validated = tracker.validate_predictions(days_old=1)
    
    if validated == 0:
        print()
        print("[TIP] No predictions to validate yet.")
        print("   Predictions must be at least 1 day old.")
        print("   Run a scan first, then come back tomorrow to validate!")
        return
    
    # Generate performance report
    report_file = tracker.generate_performance_report()
    
    if report_file:
        print(f"[FILE] Full report: {report_file}")
        print()


if __name__ == "__main__":
    main()
