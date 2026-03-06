import yfinance as yf
import json
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path to import from stock-analyzer
sys.path.insert(0, str(Path(__file__).parent))

from scorer import StockScorer

def analyze_adur():
    ticker = "ADUR"
    print(f"Analyzing {ticker}...\n")
    
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        hist = stock.history(period="1y")
        
        if hist.empty:
            print(f"No historical data available for {ticker}")
            return None
        
        # Get company info
        company_name = info.get('longName', info.get('shortName', ticker))
        sector = info.get('sector', 'N/A')
        industry = info.get('industry', 'N/A')
        
        print(f"Company: {company_name}")
        print(f"Sector: {sector}")
        print(f"Industry: {industry}")
        print()
        
        # Calculate volatility metrics
        returns = hist['Close'].pct_change().dropna()
        volatility_daily = returns.std()
        volatility_annual = volatility_daily * (252 ** 0.5)  # Annualized
        
        # Price metrics
        current_price = hist['Close'].iloc[-1]
        high_52w = hist['High'].max()
        low_52w = hist['Low'].min()
        avg_volume = hist['Volume'].mean()
        
        # Performance metrics
        price_change_1m = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-22]) - 1) * 100 if len(hist) >= 22 else None
        price_change_3m = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-66]) - 1) * 100 if len(hist) >= 66 else None
        price_change_6m = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-132]) - 1) * 100 if len(hist) >= 132 else None
        price_change_1y = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1) * 100
        
        print(f"Current Price: ${current_price:.2f}")
        print(f"52-Week High: ${high_52w:.2f}")
        print(f"52-Week Low: ${low_52w:.2f}")
        print(f"Daily Volatility: {volatility_daily*100:.2f}%")
        print(f"Annual Volatility: {volatility_annual*100:.2f}%")
        print()
        
        # Score the stock
        stock_data = {
            'ticker': ticker,
            'name': company_name,
            'info': info,
            'history': hist,
            'current_price': current_price,
            'volume': avg_volume
        }
        scorer = StockScorer()
        score_data = scorer.score_stock(stock_data)
        
        # Determine rating
        total_score = score_data['total_score']
        if total_score >= 80:
            rating = "EXCELLENT"
        elif total_score >= 70:
            rating = "VERY GOOD"
        elif total_score >= 60:
            rating = "GOOD"
        elif total_score >= 50:
            rating = "FAIR"
        elif total_score >= 40:
            rating = "POOR"
        else:
            rating = "VERY POOR"
        
        score_data['rating'] = rating
        
        print(f"Overall Score: {score_data['total_score']:.2f}/100")
        print(f"Rating: {rating}")
        print()
        
        # Prepare data for HTML report
        analysis_data = {
            'ticker': ticker,
            'company_name': company_name,
            'sector': sector,
            'industry': industry,
            'current_price': current_price,
            'high_52w': high_52w,
            'low_52w': low_52w,
            'avg_volume': avg_volume,
            'volatility_daily': volatility_daily * 100,
            'volatility_annual': volatility_annual * 100,
            'price_change_1m': price_change_1m,
            'price_change_3m': price_change_3m,
            'price_change_6m': price_change_6m,
            'price_change_1y': price_change_1y,
            'score_data': score_data,
            'info': {
                'market_cap': info.get('marketCap', 'N/A'),
                'pe_ratio': info.get('trailingPE', 'N/A'),
                'forward_pe': info.get('forwardPE', 'N/A'),
                'peg_ratio': info.get('pegRatio', 'N/A'),
                'price_to_book': info.get('priceToBook', 'N/A'),
                'debt_to_equity': info.get('debtToEquity', 'N/A'),
                'profit_margin': info.get('profitMargins', 'N/A'),
                'roe': info.get('returnOnEquity', 'N/A'),
                'rsi': score_data.get('technical_score_details', {}).get('rsi', 'N/A'),
                'beta': info.get('beta', 'N/A'),
                'dividend_yield': info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0,
            }
        }
        
        return analysis_data
        
    except Exception as e:
        print(f"Error analyzing {ticker}: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = analyze_adur()
    if result:
        # Save to JSON
        output_file = Path("reports") / "adur_analysis_data.json"
        output_file.parent.mkdir(exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2, default=str)
        
        print(f"\nData saved to {output_file}")
