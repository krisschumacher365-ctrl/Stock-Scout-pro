"""
Reporter Module
Generates HTML, CSV, and JSON reports of stock analysis results
"""

import os
import json
import csv
from datetime import datetime
from pathlib import Path
import config


class Reporter:
    """Generates reports in multiple formats"""
    
    def __init__(self):
        self.report_dir = Path(config.REPORT_DIR)
        self.report_dir.mkdir(exist_ok=True)
    
    def generate_reports(self, top_stocks, scan_stats, report_prefix=""):
        """Generate all enabled report formats"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        reports_generated = []
        
        if config.GENERATE_HTML:
            html_file = self._generate_html_report(top_stocks, scan_stats, timestamp, report_prefix)
            reports_generated.append(html_file)
        
        if config.GENERATE_CSV:
            csv_file = self._generate_csv_report(top_stocks, timestamp, report_prefix)
            reports_generated.append(csv_file)
        
        if config.GENERATE_JSON:
            json_file = self._generate_json_report(top_stocks, scan_stats, timestamp, report_prefix)
            reports_generated.append(json_file)
        
        return reports_generated
    
    def _generate_html_report(self, top_stocks, scan_stats, timestamp, report_prefix=""):
        """Generate beautiful HTML report"""
        filename = self.report_dir / f"{report_prefix}stock_report_{timestamp}.html"
        
        # Determine report title based on prefix
        if report_prefix == "low_price_":
            report_title = f"Low-Price Stock Report (Under ${config.LOW_PRICE_THRESHOLD})"
            report_subtitle = f"Small-Cap & Low-Price Opportunities (Score ≥{config.LOW_PRICE_MIN_SCORE})"
        else:
            report_title = "Stock Analysis Report"
            report_subtitle = "Top Stock Opportunities"
        
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{report_title} - {datetime.now().strftime("%B %d, %Y")}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        html {{
            scroll-behavior: smooth;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 10px 50px rgba(0,0,0,0.2);
            overflow: hidden;
        }}
        
        header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        
        header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        header p {{
            font-size: 1.2em;
            opacity: 0.9;
        }}
        
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 30px;
            background: #f8f9fa;
            border-bottom: 2px solid #e9ecef;
        }}
        
        .stat-box {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }}
        
        .stat-box .number {{
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 5px;
        }}
        
        .stat-box .label {{
            color: #6c757d;
            font-size: 0.9em;
        }}
        
        .disclaimer {{
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin: 20px 30px;
            border-radius: 4px;
        }}
        
        .disclaimer strong {{
            color: #856404;
        }}
        
        .quick-nav {{
            background: #f8f9fa;
            border: 2px solid #e9ecef;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 30px;
        }}
        
        .nav-table {{
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 6px;
            overflow: hidden;
        }}
        
        .nav-table thead {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }}
        
        .nav-table th {{
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }}
        
        .nav-table tbody tr {{
            border-bottom: 1px solid #e9ecef;
            transition: background 0.2s;
        }}
        
        .nav-table tbody tr:hover {{
            background: #f8f9fa;
        }}
        
        .nav-table td {{
            padding: 10px 12px;
        }}
        
        .nav-table a {{
            color: #667eea;
            text-decoration: none;
            font-weight: 600;
            transition: color 0.2s;
        }}
        
        .nav-table a:hover {{
            color: #764ba2;
            text-decoration: underline;
        }}
        
        .nav-rating {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 4px;
            font-size: 0.85em;
            font-weight: 600;
        }}
        
        .nav-rating.excellent {{
            background: linear-gradient(135deg, #56ab2f 0%, #a8e063 100%);
            color: white;
        }}
        
        .nav-rating.good {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }}
        
        .nav-rating.fair {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
        }}
        
        .stocks-container {{
            padding: 30px;
        }}
        
        .stock-card {{
            background: white;
            border: 1px solid #e9ecef;
            border-radius: 8px;
            margin-bottom: 20px;
            overflow: hidden;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .stock-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(0,0,0,0.1);
        }}
        
        .stock-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px;
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-bottom: 2px solid #dee2e6;
        }}
        
        .stock-title {{
            flex: 1;
        }}
        
        .stock-title h2 {{
            color: #2c3e50;
            margin-bottom: 5px;
        }}
        
        .stock-title .ticker {{
            color: #667eea;
            font-weight: bold;
            font-size: 1.1em;
        }}
        
        .stock-title .sector {{
            color: #6c757d;
            font-size: 0.9em;
        }}
        
        .stock-score {{
            text-align: right;
        }}
        
        .score-circle {{
            width: 80px;
            height: 80px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5em;
            font-weight: bold;
            color: white;
            margin: 0 auto;
        }}
        
        .score-excellent {{ background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }}
        .score-good {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }}
        .score-fair {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }}
        
        .rating {{
            font-size: 0.8em;
            margin-top: 5px;
            font-weight: bold;
        }}
        
        .stock-body {{
            padding: 20px;
        }}
        
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        
        .metric {{
            background: #f8f9fa;
            padding: 12px;
            border-radius: 6px;
        }}
        
        .metric .label {{
            font-size: 0.85em;
            color: #6c757d;
            margin-bottom: 5px;
        }}
        
        .metric .value {{
            font-size: 1.2em;
            font-weight: bold;
            color: #2c3e50;
        }}
        
        .reasons {{
            margin: 20px 0;
        }}
        
        .reasons h3 {{
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 1.1em;
        }}
        
        .reasons ul {{
            list-style: none;
        }}
        
        .reasons li {{
            padding: 8px 0;
            padding-left: 25px;
            position: relative;
        }}
        
        .reasons li:before {{
            content: "✓";
            position: absolute;
            left: 0;
            color: #28a745;
            font-weight: bold;
        }}
        
        .warnings {{
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            border-radius: 4px;
            margin-top: 15px;
        }}
        
        .warnings h4 {{
            color: #856404;
            margin-bottom: 10px;
        }}
        
        .warnings ul {{
            list-style: none;
        }}
        
        .warnings li {{
            padding: 5px 0;
            padding-left: 20px;
            position: relative;
            color: #856404;
        }}
        
        .warnings li:before {{
            content: "⚠";
            position: absolute;
            left: 0;
        }}
        
        .signals {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 15px;
        }}
        
        .signal-badge {{
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 500;
        }}
        
        .signal-bullish {{
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }}
        
        .signal-bearish {{
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }}
        
        .signal-neutral {{
            background: #d1ecf1;
            color: #0c5460;
            border: 1px solid #bee5eb;
        }}
        
        .potential {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            border-radius: 6px;
            margin-top: 15px;
        }}
        
        .potential-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 15px;
            margin-top: 10px;
        }}
        
        .potential-item {{
            text-align: center;
        }}
        
        .potential-item .label {{
            font-size: 0.85em;
            opacity: 0.9;
        }}
        
        .potential-item .value {{
            font-size: 1.3em;
            font-weight: bold;
            margin-top: 5px;
        }}
        
        footer {{
            background: #2c3e50;
            color: white;
            text-align: center;
            padding: 20px;
            font-size: 0.9em;
        }}
        
        @media print {{
            body {{ background: white; padding: 0; }}
            .container {{ box-shadow: none; }}
            .stock-card {{ page-break-inside: avoid; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📈 {report_title}</h1>
            <p>{report_subtitle}</p>
            <p style="margin-top: 10px; font-size: 0.9em; opacity: 0.9;">{datetime.now().strftime("%B %d, %Y at %I:%M %p")}</p>
        </header>
        
        <div class="stats">
            <div class="stat-box">
                <div class="number">{scan_stats.get('total_scanned', 0)}</div>
                <div class="label">Stocks Scanned</div>
            </div>
            <div class="stat-box">
                <div class="number">{scan_stats.get('passed_filters', 0)}</div>
                <div class="label">Passed Filters</div>
            </div>
            <div class="stat-box">
                <div class="number">{len(top_stocks)}</div>
                <div class="label">Top Opportunities</div>
            </div>
            <div class="stat-box">
                <div class="number">{scan_stats.get('scan_time', 'N/A')}</div>
                <div class="label">Scan Duration</div>
            </div>
        </div>
        
        <div class="disclaimer">
            <strong>⚠ DISCLAIMER:</strong> This report is for educational and informational purposes only. 
            Stock predictions are estimates based on historical data and technical indicators. 
            Past performance does not guarantee future results. Always do your own research and consult 
            with a qualified financial advisor before making investment decisions.
        </div>
        
        <div class="stocks-container">
            <h2 style="margin-bottom: 20px; color: #2c3e50;">🎯 Top {len(top_stocks)} Stock Opportunities</h2>
            
            <!-- Quick Navigation Table -->
            <div class="quick-nav">
                <h3 style="margin-bottom: 15px; color: #667eea;">📋 Quick Navigation</h3>
                <table class="nav-table">
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Ticker</th>
                            <th>Company</th>
                            <th>Score</th>
                            <th>Rating</th>
                            <th>Potential</th>
                        </tr>
                    </thead>
                    <tbody>
                        {self._generate_nav_table_rows(top_stocks)}
                    </tbody>
                </table>
            </div>
            
            <h2 style="margin: 40px 0 20px 0; color: #2c3e50;">📊 Detailed Analysis</h2>
            
            {self._generate_stock_cards_html(top_stocks)}
        </div>
        
        <footer>
            <p>Generated by Stock Analyzer | Data provided by yfinance | For educational purposes only</p>
            <p style="margin-top: 10px; font-size: 0.85em; opacity: 0.8;">
                Report generated: {datetime.now().isoformat()}
            </p>
        </footer>
    </div>
</body>
</html>
"""
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✓ HTML report generated: {filename}")
        return filename
    
    def _generate_nav_table_rows(self, stocks):
        """Generate navigation table rows with links to stock cards"""
        rows_html = ""
        
        for rank, stock in enumerate(stocks, 1):
            # Determine rating class
            rating = stock['rating']
            if rating == 'EXCELLENT':
                rating_class = 'excellent'
            elif rating == 'GOOD':
                rating_class = 'good'
            else:
                rating_class = 'fair'
            
            # Truncate company name if too long
            name = stock['name']
            if len(name) > 40:
                name = name[:37] + '...'
            
            rows_html += f"""
                        <tr>
                            <td><strong>{rank}</strong></td>
                            <td><a href="#stock-{rank}">{stock['ticker']}</a></td>
                            <td>{name}</td>
                            <td><strong>{stock['total_score']:.1f}</strong></td>
                            <td><span class="nav-rating {rating_class}">{rating}</span></td>
                            <td><strong>{stock['potential_return']}</strong></td>
                        </tr>"""
        
        return rows_html
    
    def _generate_stock_cards_html(self, stocks):
        """Generate HTML for individual stock cards"""
        cards_html = ""
        
        for rank, stock in enumerate(stocks, 1):
            # Determine score color class
            score = stock['total_score']
            if score >= config.EXCELLENT_THRESHOLD:
                score_class = "score-excellent"
            elif score >= config.GOOD_THRESHOLD:
                score_class = "score-good"
            else:
                score_class = "score-fair"
            
            # Format market cap
            market_cap = stock.get('market_cap')
            if market_cap:
                if market_cap >= 1_000_000_000_000:
                    market_cap_str = f"${market_cap/1_000_000_000_000:.2f}T"
                elif market_cap >= 1_000_000_000:
                    market_cap_str = f"${market_cap/1_000_000_000:.2f}B"
                else:
                    market_cap_str = f"${market_cap/1_000_000:.2f}M"
            else:
                market_cap_str = "N/A"
            
            # Build metrics HTML
            metrics_html = ""
            key_metrics = stock.get('key_metrics', {})
            for label, value in key_metrics.items():
                if value is not None:
                    # Format value
                    if isinstance(value, float):
                        if label in ['Profit_Margin', 'ROE', 'Revenue_Growth']:
                            formatted_value = f"{value*100:.1f}%"
                        elif label in ['1W_Change', '1M_Change']:
                            formatted_value = f"{value:+.1f}%"
                        else:
                            formatted_value = f"{value:.2f}"
                    else:
                        formatted_value = str(value)
                    
                    label_display = label.replace('_', ' ')
                    metrics_html += f"""
                    <div class="metric">
                        <div class="label">{label_display}</div>
                        <div class="value">{formatted_value}</div>
                    </div>
                    """
            
            # Build reasons HTML
            reasons_html = "<ul>"
            for reason in stock.get('reasons', []):
                reasons_html += f"<li>{reason}</li>"
            reasons_html += "</ul>"
            
            # Build warnings HTML
            warnings_html = ""
            warnings = stock.get('warnings', [])
            if warnings:
                warnings_html = '<div class="warnings"><h4>⚠ Risk Factors:</h4><ul>'
                for warning in warnings:
                    warnings_html += f"<li>{warning}</li>"
                warnings_html += "</ul></div>"
            
            # Build signals HTML
            signals_html = '<div class="signals">'
            for signal in stock.get('signals', []):
                signal_class = f"signal-{signal['type']}"
                signals_html += f'<span class="{signal_class} signal-badge">{signal["name"]}</span>'
            signals_html += '</div>'
            
            # Build card
            card_html = f"""
            <div class="stock-card" id="stock-{rank}">
                <div class="stock-header">
                    <div class="stock-title">
                        <h2>#{rank} - {stock['name']}</h2>
                        <div>
                            <span class="ticker">{stock['ticker']}</span> | 
                            <span class="sector">{stock.get('sector', 'Unknown')} - {stock.get('industry', 'Unknown')}</span>
                        </div>
                        <div style="margin-top: 8px; color: #495057;">
                            <strong>${stock['current_price']:.2f}</strong> | Market Cap: {market_cap_str}
                        </div>
                    </div>
                    <div class="stock-score">
                        <div class="score-circle {score_class}">
                            {score:.0f}
                        </div>
                        <div class="rating">{stock['rating']}</div>
                    </div>
                </div>
                
                <div class="stock-body">
                    <div class="potential">
                        <h3 style="margin-bottom: 10px;">📊 Growth Potential</h3>
                        <div class="potential-grid">
                            <div class="potential-item">
                                <div class="label">Estimated Return</div>
                                <div class="value">{stock['potential_return']}</div>
                            </div>
                            <div class="potential-item">
                                <div class="label">Confidence</div>
                                <div class="value">{stock['confidence']}</div>
                            </div>
                            <div class="potential-item">
                                <div class="label">Timeframe</div>
                                <div class="value">{stock['timeframe']}</div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="metrics-grid">
                        {metrics_html}
                    </div>
                    
                    <div class="reasons">
                        <h3>✓ Why This Stock?</h3>
                        {reasons_html}
                    </div>
                    
                    {warnings_html}
                    
                    <div style="margin-top: 15px;">
                        <h4 style="margin-bottom: 10px; color: #2c3e50;">Technical Signals:</h4>
                        {signals_html}
                    </div>
                    
                    <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #e9ecef; font-size: 0.9em; color: #6c757d;">
                        <strong>Component Scores:</strong> 
                        Fundamental: {stock['fundamental_score']:.0f} | 
                        Technical: {stock['technical_score']:.0f} | 
                        Momentum: {stock['momentum_score']:.0f} | 
                        Volume: {stock['volume_score']:.0f}<br/>
                        <span style="color: #28a745;">🎯 Data Confidence: {stock.get('data_confidence_score', 50):.0f} | 
                        📊 Insider: {stock.get('insider_activity_score', 50):.0f} | 
                        🔥 Short Interest: {stock.get('short_interest_score', 50):.0f}</span>
                    </div>
                </div>
            </div>
            """
            
            cards_html += card_html
        
        return cards_html
    
    def _generate_csv_report(self, top_stocks, timestamp, report_prefix=""):
        """Generate CSV report for Excel analysis"""
        filename = self.report_dir / f"{report_prefix}stock_report_{timestamp}.csv"
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            if not top_stocks:
                return filename
            
            # Define CSV columns
            fieldnames = [
                'Rank', 'Ticker', 'Name', 'Price', 'Market_Cap', 'Sector', 'Industry',
                'Total_Score', 'Rating', 'Potential_Return', 'Confidence', 'Timeframe',
                'Fundamental_Score', 'Technical_Score', 'Momentum_Score', 'Volume_Score',
                'Data_Confidence_Score', 'Insider_Activity_Score', 'Short_Interest_Score',
                'PE_Ratio', 'Price_to_Book', 'Debt_to_Equity', 'ROE', 'Profit_Margin',
                'Revenue_Growth', 'RSI', 'Volume_Ratio', '1W_Change', '1M_Change',
                'Top_Reason'
            ]
            
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for rank, stock in enumerate(top_stocks, 1):
                key_metrics = stock.get('key_metrics', {})
                market_cap = stock.get('market_cap', 0)
                
                row = {
                    'Rank': rank,
                    'Ticker': stock['ticker'],
                    'Name': stock['name'],
                    'Price': f"{stock['current_price']:.2f}",
                    'Market_Cap': market_cap,
                    'Sector': stock.get('sector', ''),
                    'Industry': stock.get('industry', ''),
                    'Total_Score': f"{stock['total_score']:.2f}",
                    'Rating': stock['rating'],
                    'Potential_Return': stock['potential_return'],
                    'Confidence': stock['confidence'],
                    'Timeframe': stock['timeframe'],
                    'Fundamental_Score': f"{stock['fundamental_score']:.2f}",
                    'Technical_Score': f"{stock['technical_score']:.2f}",
                    'Momentum_Score': f"{stock['momentum_score']:.2f}",
                    'Volume_Score': f"{stock['volume_score']:.2f}",
                    'Data_Confidence_Score': f"{stock.get('data_confidence_score', 50):.2f}",
                    'Insider_Activity_Score': f"{stock.get('insider_activity_score', 50):.2f}",
                    'Short_Interest_Score': f"{stock.get('short_interest_score', 50):.2f}",
                    'PE_Ratio': key_metrics.get('PE_Ratio', ''),
                    'Price_to_Book': key_metrics.get('Price_to_Book', ''),
                    'Debt_to_Equity': key_metrics.get('Debt_to_Equity', ''),
                    'ROE': key_metrics.get('ROE', ''),
                    'Profit_Margin': key_metrics.get('Profit_Margin', ''),
                    'Revenue_Growth': key_metrics.get('Revenue_Growth', ''),
                    'RSI': key_metrics.get('RSI', ''),
                    'Volume_Ratio': key_metrics.get('Volume_Ratio', ''),
                    '1W_Change': key_metrics.get('1W_Change', ''),
                    '1M_Change': key_metrics.get('1M_Change', ''),
                    'Top_Reason': stock['reasons'][0] if stock.get('reasons') else ''
                }
                
                writer.writerow(row)
        
        print(f"✓ CSV report generated: {filename}")
        return filename
    
    def _generate_json_report(self, top_stocks, scan_stats, timestamp, report_prefix=""):
        """Generate JSON report for programmatic access"""
        filename = self.report_dir / f"{report_prefix}stock_report_{timestamp}.json"
        
        report_data = {
            'generated_at': datetime.now().isoformat(),
            'scan_statistics': scan_stats,
            'top_stocks': top_stocks
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        print(f"✓ JSON report generated: {filename}")
        return filename


# Test function
if __name__ == "__main__":
    print("Testing Reporter...")
    
    # Sample data
    test_stocks = [
        {
            'ticker': 'AAPL',
            'name': 'Apple Inc.',
            'current_price': 178.50,
            'market_cap': 2_800_000_000_000,
            'sector': 'Technology',
            'industry': 'Consumer Electronics',
            'total_score': 85.5,
            'rating': 'EXCELLENT',
            'potential_return': '25%',
            'confidence': '75%',
            'timeframe': '2-4 weeks',
            'fundamental_score': 88,
            'technical_score': 82,
            'momentum_score': 90,
            'volume_score': 75,
            'reasons': [
                'Strong fundamentals (score: 88/100)',
                'Bullish technical setup (score: 82/100)',
                'Strong upward momentum (score: 90/100)'
            ],
            'warnings': ['High valuation (P/E: 29.5)'],
            'signals': [
                {'type': 'bullish', 'name': 'Golden Cross'},
                {'type': 'bullish', 'name': 'Volume Surge'}
            ],
            'key_metrics': {
                'PE_Ratio': 29.5,
                'ROE': 0.42,
                'Profit_Margin': 0.26,
                'RSI': 65,
                '1W_Change': 3.5,
                '1M_Change': 12.3
            }
        }
    ]
    
    scan_stats = {
        'total_scanned': 2500,
        'passed_filters': 156,
        'scan_time': '5m 23s'
    }
    
    reporter = Reporter()
    reports = reporter.generate_reports(test_stocks, scan_stats)
    
    print(f"\nGenerated {len(reports)} reports:")
    for report in reports:
        print(f"  {report}")
