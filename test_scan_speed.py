"""Quick test for scan performance."""
import time
from headless_scanner import HeadlessScanner

scanner = HeadlessScanner()

# Test TURBO mode (cached data)
print("\n=== TURBO MODE (cached data) ===")
start = time.time()
results = scanner.run_scan(scan_type='both', max_stocks=200, turbo=True)
elapsed = time.time() - start

print(f'\n=== TURBO TIMING ===')
print(f'Stocks scanned: 200')
print(f'Time taken: {elapsed:.1f} seconds')
print(f'Rate: {200/elapsed:.1f} stocks/sec')
print(f'Pre-breakout: {len(results["prebreakout"])} found')
print(f'Breakout: {len(results["breakout"])} found')
