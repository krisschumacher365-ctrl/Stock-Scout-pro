"""
Generate HTML Report from Breakout Hunt Results
Creates a nice visual report you can open in a browser
"""

import json
from pathlib import Path
from datetime import datetime


def generate_html_report(results=None, filename=None):
    """Generate HTML report from results or latest JSON"""
    
    # Load results if not provided
    if results is None:
        results_dir = Path("breakout_alerts")
        json_files = sorted(results_dir.glob("*.json"), reverse=True)
        
        if not json_files:
            print("No results found. Run 'python scout.py daily' first.")
            return None
        
        latest = json_files[0]
        print(f"Loading: {latest}")
        
        with open(latest) as f:
            data = json.load(f)
        
        # Handle different formats
        if 'strong_buys' in data:
            results = data.get('strong_buys', []) + data.get('buys', []) + data.get('watch', [])
        else:
            results = data
    
    # Generate HTML
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Breakout Report - {timestamp}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #eee;
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{
            text-align: center;
            font-size: 2.5rem;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #00d4ff, #00ff88);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .subtitle {{ text-align: center; color: #888; margin-bottom: 30px; }}
        
        .section {{ margin-bottom: 40px; }}
        .section-title {{
            font-size: 1.5rem;
            padding: 10px 20px;
            margin-bottom: 20px;
            border-radius: 10px;
            display: inline-block;
        }}
        .strong-buy {{ background: linear-gradient(90deg, #00ff88, #00cc6a); color: #000; }}
        .buy {{ background: linear-gradient(90deg, #00d4ff, #0099cc); color: #000; }}
        .watch {{ background: linear-gradient(90deg, #ffcc00, #ff9900); color: #000; }}
        .avoid {{ background: linear-gradient(90deg, #ff4444, #cc0000); color: #fff; }}
        
        .stocks {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(350px, 1fr)); gap: 20px; }}
        
        .stock-card {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 20px;
            border: 1px solid rgba(255,255,255,0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }}
        .stock-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        }}
        
        .stock-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }}
        .ticker {{
            font-size: 1.8rem;
            font-weight: bold;
            color: #00d4ff;
        }}
        .price {{
            font-size: 1.3rem;
            color: #00ff88;
        }}
        
        .scores {{
            display: flex;
            gap: 20px;
            margin-bottom: 15px;
        }}
        .score {{
            flex: 1;
            text-align: center;
            padding: 10px;
            border-radius: 10px;
            background: rgba(0,0,0,0.2);
        }}
        .score-label {{ font-size: 0.8rem; color: #888; }}
        .score-value {{ font-size: 1.5rem; font-weight: bold; }}
        .score-breakout .score-value {{ color: #00ff88; }}
        .score-risk .score-value {{ color: #ff4444; }}
        
        .signals, .risks {{
            margin-bottom: 10px;
        }}
        .signal, .risk {{
            font-size: 0.9rem;
            padding: 5px 10px;
            margin: 3px 0;
            border-radius: 5px;
        }}
        .signal {{ background: rgba(0,255,136,0.1); border-left: 3px solid #00ff88; }}
        .risk {{ background: rgba(255,68,68,0.1); border-left: 3px solid #ff4444; }}
        
        .recommendation {{
            text-align: center;
            padding: 10px;
            border-radius: 10px;
            font-weight: bold;
            font-size: 1.1rem;
        }}
        .rec-STRONG_BUY {{ background: linear-gradient(90deg, #00ff88, #00cc6a); color: #000; }}
        .rec-BUY {{ background: linear-gradient(90deg, #00d4ff, #0099cc); color: #000; }}
        .rec-WATCH {{ background: linear-gradient(90deg, #ffcc00, #ff9900); color: #000; }}
        .rec-HOLD {{ background: rgba(255,255,255,0.1); color: #888; }}
        .rec-AVOID {{ background: linear-gradient(90deg, #ff4444, #cc0000); color: #fff; }}
        
        .empty {{ text-align: center; color: #666; padding: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 BREAKOUT REPORT</h1>
        <p class="subtitle">Generated: {timestamp} | {len(results)} stocks analyzed</p>
"""
    
    # Group by recommendation
    groups = {
        'STRONG_BUY': [],
        'BUY': [],
        'WATCH': [],
        'HOLD': [],
        'AVOID': []
    }
    
    for r in results:
        rec = r.get('recommendation', 'HOLD')
        if rec in groups:
            groups[rec].append(r)
    
    # Generate sections
    section_info = [
        ('STRONG_BUY', 'strong-buy', '🚀 STRONG BUY'),
        ('BUY', 'buy', '📈 BUY'),
        ('WATCH', 'watch', '👁️ WATCH LIST'),
        ('AVOID', 'avoid', '⚠️ AVOID')
    ]
    
    for rec_type, css_class, title in section_info:
        stocks = groups[rec_type]
        
        html += f"""
        <div class="section">
            <div class="section-title {css_class}">{title} ({len(stocks)})</div>
            <div class="stocks">
"""
        
        if stocks:
            for stock in stocks[:10]:  # Limit to 10 per section
                ticker = stock.get('ticker', 'N/A')
                breakout = stock.get('breakout', {})
                risk = stock.get('risk', {})
                
                price = breakout.get('price', 0)
                bs = breakout.get('breakout_score', 0)
                rs = risk.get('risk_score', 0)
                signals = breakout.get('signals', [])[:3]
                risks = risk.get('risk_factors', [])[:2]
                rec = stock.get('recommendation', 'N/A')
                
                html += f"""
                <div class="stock-card">
                    <div class="stock-header">
                        <span class="ticker">{ticker}</span>
                        <span class="price">${price:.2f}</span>
                    </div>
                    <div class="scores">
                        <div class="score score-breakout">
                            <div class="score-label">BREAKOUT</div>
                            <div class="score-value">{bs}</div>
                        </div>
                        <div class="score score-risk">
                            <div class="score-label">RISK</div>
                            <div class="score-value">{rs}</div>
                        </div>
                    </div>
                    <div class="signals">
"""
                for sig in signals:
                    html += f'                        <div class="signal">✓ {sig}</div>\n'
                
                html += '                    </div>\n                    <div class="risks">\n'
                
                for r in risks:
                    html += f'                        <div class="risk">⚠ {r}</div>\n'
                
                html += f"""                    </div>
                    <div class="recommendation rec-{rec}">{rec.replace('_', ' ')}</div>
                </div>
"""
        else:
            html += '                <div class="empty">No stocks in this category</div>\n'
        
        html += """            </div>
        </div>
"""
    
    html += """
    </div>
</body>
</html>
"""
    
    # Save report
    if filename is None:
        timestamp_file = datetime.now().strftime("%Y-%m-%d_%H-%M")
        filename = Path("reports") / f"breakout_report_{timestamp_file}.html"
    
    Path("reports").mkdir(exist_ok=True)
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"\n✓ HTML Report saved: {filename}")
    print(f"  Open in browser: file:///{filename.absolute()}")
    
    return filename


if __name__ == "__main__":
    generate_html_report()
