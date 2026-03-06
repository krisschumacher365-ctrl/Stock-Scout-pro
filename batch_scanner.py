"""
Batch Scanner Module
Splits ticker universe into alphabetical batches for parallel/sequential scanning
Prevents timeouts and memory issues with large stock universes
"""

import os
import json
from pathlib import Path
from datetime import datetime
import config


class BatchScanner:
    """Manages batch-based stock scanning"""
    
    def __init__(self):
        self.batch_dir = Path("batch_results")
        self.batch_dir.mkdir(exist_ok=True)
    
    def split_tickers_by_letter(self, tickers, letters_per_batch=5):
        """
        Split tickers into alphabetical batches
        
        Args:
            tickers: List of ticker symbols
            letters_per_batch: How many starting letters per batch (default: 5)
        
        Returns:
            Dict of {batch_name: [tickers]}
        """
        batches = {}
        
        # Define batch ranges
        if letters_per_batch == 5:
            batch_ranges = [
                ('A-E', 'ABCDE'),
                ('F-J', 'FGHIJ'),
                ('K-O', 'KLMNO'),
                ('P-T', 'PQRST'),
                ('U-Z', 'UVWXYZ')
            ]
        else:
            # Fallback to single letter batches
            import string
            batch_ranges = [(letter, letter) for letter in string.ascii_uppercase]
        
        # Assign tickers to batches
        for batch_name, letters in batch_ranges:
            batch_tickers = [
                ticker for ticker in tickers 
                if ticker[0].upper() in letters
            ]
            if batch_tickers:
                batches[batch_name] = sorted(batch_tickers)
        
        return batches
    
    def save_batch_results(self, batch_name, scored_stocks, stats):
        """Save batch results to JSON file"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = self.batch_dir / f"batch_{batch_name}_{timestamp}.json"
        
        data = {
            'batch_name': batch_name,
            'timestamp': timestamp,
            'stats': stats,
            'stocks': scored_stocks
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"✓ Batch {batch_name} saved to {filename}")
        return filename
    
    def load_batch_results(self, batch_file):
        """Load batch results from JSON file"""
        with open(batch_file, 'r') as f:
            data = json.load(f)
        return data
    
    def merge_batch_results(self, batch_files=None):
        """
        Merge results from multiple batch files
        
        Args:
            batch_files: List of batch result files (or None to use latest)
        
        Returns:
            (merged_stocks, merged_stats)
        """
        if batch_files is None:
            # Find all batch files
            batch_files = sorted(self.batch_dir.glob("batch_*.json"))
            
            if not batch_files:
                print("⚠ No batch files found")
                return [], {}
        
        print(f"\n📊 Merging {len(batch_files)} batch files...")
        
        all_stocks = []
        total_stats = {
            'total_scanned': 0,
            'passed_filters': 0,
            'failed_filters': 0,
            'errors': 0,
            'batches_processed': 0
        }
        
        for batch_file in batch_files:
            try:
                data = self.load_batch_results(batch_file)
                
                # Merge stocks
                all_stocks.extend(data['stocks'])
                
                # Merge stats
                batch_stats = data['stats']
                total_stats['total_scanned'] += batch_stats.get('total_scanned', 0)
                total_stats['passed_filters'] += batch_stats.get('passed_filters', 0)
                total_stats['failed_filters'] += batch_stats.get('failed_filters', 0)
                total_stats['errors'] += batch_stats.get('errors', 0)
                total_stats['batches_processed'] += 1
                
                print(f"  ✓ Merged batch {data['batch_name']}: {len(data['stocks'])} stocks")
                
            except Exception as e:
                print(f"  ✗ Error loading {batch_file}: {e}")
                continue
        
        # Balanced representation: Get top stocks from each letter group
        balanced_stocks = self._balance_by_letter_group(all_stocks)
        
        print(f"\n✓ Merge complete: {len(balanced_stocks)} stocks (balanced across all letter groups)")
        
        return balanced_stocks, total_stats
    
    def _balance_by_letter_group(self, all_stocks, top_per_group=10):
        """
        Get balanced representation from each letter group
        Ensures stocks from all letters appear in final report
        
        Args:
            all_stocks: All qualified stocks
            top_per_group: Top N stocks from each letter group (default: 10)
        
        Returns:
            Balanced list of stocks
        """
        letter_groups = {
            'A-E': 'ABCDE',
            'F-J': 'FGHIJ',
            'K-O': 'KLMNO',
            'P-T': 'PQRST',
            'U-Z': 'UVWXYZ'
        }
        
        balanced = []
        group_counts = {}
        
        # Group stocks by letter range
        grouped_stocks = {group: [] for group in letter_groups.keys()}
        
        for stock in all_stocks:
            ticker = stock['ticker']
            first_letter = ticker[0].upper()
            
            # Find which group this stock belongs to
            for group_name, letters in letter_groups.items():
                if first_letter in letters:
                    grouped_stocks[group_name].append(stock)
                    break
        
        # Get top N from each group
        for group_name, stocks in grouped_stocks.items():
            if stocks:
                # Sort by score within group
                stocks.sort(key=lambda x: x['total_score'], reverse=True)
                
                # Take top N
                top_stocks = stocks[:top_per_group]
                balanced.extend(top_stocks)
                group_counts[group_name] = len(top_stocks)
                
                print(f"  • {group_name}: {len(top_stocks)} stocks (top score: {top_stocks[0]['total_score']:.1f})")
        
        # Sort final list by score
        balanced.sort(key=lambda x: x['total_score'], reverse=True)
        
        return balanced
    
    def get_batch_summary(self):
        """Get summary of all batch results"""
        batch_files = sorted(self.batch_dir.glob("batch_*.json"))
        
        if not batch_files:
            return "No batch results found"
        
        summary = "\n" + "=" * 80 + "\n"
        summary += " " * 25 + "BATCH SCAN SUMMARY\n"
        summary += "=" * 80 + "\n\n"
        
        for batch_file in batch_files:
            try:
                data = self.load_batch_results(batch_file)
                batch_name = data['batch_name']
                timestamp = data['timestamp']
                stats = data['stats']
                num_stocks = len(data['stocks'])
                
                summary += f"Batch {batch_name} ({timestamp}):\n"
                summary += f"  Scanned: {stats.get('total_scanned', 0)}\n"
                summary += f"  Qualified: {stats.get('passed_filters', 0)}\n"
                summary += f"  In Report: {num_stocks}\n"
                summary += f"  Failed: {stats.get('failed_filters', 0)}\n"
                summary += f"  Errors: {stats.get('errors', 0)}\n\n"
                
            except Exception as e:
                summary += f"Error reading {batch_file}: {e}\n\n"
        
        return summary


if __name__ == "__main__":
    # Test batch splitting
    test_tickers = ['AAPL', 'AMD', 'MSFT', 'NVDA', 'TSLA', 'GOOGL', 'META', 'AMZN']
    
    scanner = BatchScanner()
    batches = scanner.split_tickers_by_letter(test_tickers)
    
    print("Test Batch Split:")
    for batch_name, tickers in batches.items():
        print(f"  {batch_name}: {tickers}")
