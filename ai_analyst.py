"""
AI Analyst Module
Uses collected stock data to query AI for intelligent insights
Instead of scanning thousands of stocks, we ask the AI smart questions
"""

import json
import os
from pathlib import Path
from datetime import datetime, timedelta
import requests
from typing import Optional

import config


class AIAnalyst:
    """Query AI for stock analysis using cached data"""
    
    def __init__(self):
        self.cache_dir = Path("cache")
        self.reports_dir = Path("reports")
        self.results_dir = Path("ai_insights")
        self.results_dir.mkdir(exist_ok=True)
        
        # API Configuration - supports multiple providers
        self.api_key = os.getenv("OPENAI_API_KEY") or os.getenv("AI_API_KEY")
        self.api_url = os.getenv("AI_API_URL", "https://api.openai.com/v1/chat/completions")
        self.model = os.getenv("AI_MODEL", "gpt-4o")
    
    def refresh_data(self, count=50):
        """Refresh cached data before analysis"""
        from cache_updater import CacheUpdater
        updater = CacheUpdater()
        return updater.quick_update(count)
    
    def refresh_and_ask(self, question: str, refresh_count=30):
        """Refresh data then ask a question"""
        print(f"\n📊 Refreshing {refresh_count} stocks first...")
        self.refresh_data(refresh_count)
        print(f"\n🤖 Now analyzing...")
        return self.ask(question)
        
    def load_cached_stocks(self, limit=None):
        """Load all cached stock data"""
        stocks = []
        cache_files = list(self.cache_dir.glob("*.json"))
        
        if limit:
            cache_files = cache_files[:limit]
        
        for cache_file in cache_files:
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    # Extract key metrics for AI analysis
                    summary = self._extract_summary(data)
                    if summary:
                        stocks.append(summary)
            except Exception as e:
                continue
                
        return stocks
    
    def _extract_summary(self, stock_data):
        """Extract key metrics from cached stock data for AI"""
        try:
            ticker = stock_data.get('ticker', 'UNKNOWN')
            
            # Handle nested short_interest and insider_activity
            short_interest = stock_data.get('short_interest', {})
            if isinstance(short_interest, dict):
                short_pct = short_interest.get('short_percent', 0)
                squeeze_score = short_interest.get('squeeze_score', 0)
            else:
                short_pct = short_interest if short_interest else 0
                squeeze_score = 0
            
            insider = stock_data.get('insider_activity', {})
            if isinstance(insider, dict):
                insider_score = insider.get('score', 50)
                insider_signal = insider.get('signal', 'NEUTRAL')
            else:
                insider_score = 50
                insider_signal = 'NEUTRAL'
            
            # Get confidence info
            confidence = stock_data.get('confidence', {})
            if isinstance(confidence, dict):
                conf_score = confidence.get('overall_confidence', 0)
                conf_grade = confidence.get('grade', 'N/A')
            else:
                conf_score = 0
                conf_grade = 'N/A'
            
            return {
                'ticker': ticker,
                'name': stock_data.get('name'),
                'price': stock_data.get('current_price'),
                'market_cap': stock_data.get('market_cap'),
                'pe_ratio': stock_data.get('pe_ratio'),
                'forward_pe': stock_data.get('forward_pe'),
                'volume': stock_data.get('avg_volume'),
                'debt_equity': stock_data.get('debt_to_equity'),
                'current_ratio': stock_data.get('current_ratio'),
                'revenue_growth': stock_data.get('revenue_growth'),
                'earnings_growth': stock_data.get('earnings_growth'),
                'profit_margin': stock_data.get('profit_margin'),
                'roe': stock_data.get('roe'),
                'short_pct': short_pct,
                'squeeze_score': squeeze_score,
                'insider_score': insider_score,
                'insider_signal': insider_signal,
                'sector': stock_data.get('sector'),
                'industry': stock_data.get('industry'),
                'confidence': conf_score,
                'grade': conf_grade
            }
        except:
            return None
    
    def query_ai(self, prompt: str, stock_data: list = None, max_stocks: int = 100) -> Optional[str]:
        """
        Query AI with a specific question about stocks
        
        Args:
            prompt: What you want to know (e.g., "Find short squeeze candidates")
            stock_data: List of stock summaries (or None to load from cache)
            max_stocks: Max stocks to include in context
            
        Returns:
            AI response text
        """
        if not self.api_key:
            return self._local_analysis(prompt, stock_data or self.load_cached_stocks(max_stocks))
        
        if stock_data is None:
            stock_data = self.load_cached_stocks(max_stocks)
        
        # Build the context
        context = self._build_context(stock_data)
        
        # Build the full prompt
        full_prompt = f"""You are a professional stock analyst. I have collected data on {len(stock_data)} stocks.

DATA:
{context}

USER QUESTION:
{prompt}

Please analyze this data and provide specific, actionable insights with ticker symbols and reasoning.
Format your response with:
1. Summary of findings
2. Top picks (if applicable) with reasons
3. Risk factors to watch
"""
        
        try:
            response = requests.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": "You are a professional stock analyst providing data-driven insights."},
                        {"role": "user", "content": full_prompt}
                    ],
                    "max_tokens": 2000,
                    "temperature": 0.7
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                print(f"API Error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"Error querying AI: {e}")
            return None
    
    def _build_context(self, stock_data):
        """Build a condensed context string for the AI"""
        lines = []
        for stock in stock_data:
            if stock:
                line = f"{stock['ticker']}"
                if stock.get('name'):
                    line += f" ({stock['name'][:20]})"
                line += ": "
                parts = []
                if stock.get('price'):
                    parts.append(f"${stock['price']:.2f}")
                if stock.get('market_cap'):
                    mc = stock['market_cap']
                    if mc >= 1e9:
                        parts.append(f"MCap ${mc/1e9:.1f}B")
                    elif mc >= 1e6:
                        parts.append(f"MCap ${mc/1e6:.1f}M")
                if stock.get('pe_ratio') and stock['pe_ratio'] > 0:
                    parts.append(f"P/E {stock['pe_ratio']:.1f}")
                if stock.get('revenue_growth'):
                    parts.append(f"RevG {stock['revenue_growth']*100:.0f}%")
                if stock.get('earnings_growth'):
                    parts.append(f"EarnG {stock['earnings_growth']*100:.0f}%")
                if stock.get('profit_margin'):
                    parts.append(f"Margin {stock['profit_margin']*100:.0f}%")
                if stock.get('short_pct') and stock['short_pct'] > 5:
                    parts.append(f"SI {stock['short_pct']:.0f}%")
                if stock.get('insider_signal') and stock['insider_signal'] != 'NEUTRAL':
                    parts.append(f"Insider:{stock['insider_signal']}")
                if stock.get('sector'):
                    parts.append(stock['sector'])
                    
                line += ", ".join(parts)
                lines.append(line)
        
        return "\n".join(lines)
    
    def _local_analysis(self, prompt: str, stock_data: list) -> str:
        """Perform local analysis when no API key is configured"""
        prompt_lower = prompt.lower()
        
        result = f"\n{'='*60}\n"
        result += f"LOCAL ANALYSIS (No AI API configured)\n"
        result += f"Query: {prompt}\n"
        result += f"{'='*60}\n\n"
        
        # Filter and sort based on query intent
        if 'squeeze' in prompt_lower or 'short' in prompt_lower:
            # Short squeeze candidates
            candidates = [s for s in stock_data if s and s.get('short_pct', 0) > 5]
            candidates.sort(key=lambda x: x.get('short_pct', 0), reverse=True)
            result += "HIGH SHORT INTEREST STOCKS:\n"
            for s in candidates[:10]:
                result += f"  {s['ticker']}: {s.get('short_pct', 0):.1f}% SI, Squeeze Score: {s.get('squeeze_score', 0)}\n"
                
        elif 'growth' in prompt_lower:
            # Growth stocks
            candidates = [s for s in stock_data if s and s.get('revenue_growth', 0) and s.get('revenue_growth', 0) > 0.1]
            candidates.sort(key=lambda x: x.get('revenue_growth', 0), reverse=True)
            result += "HIGH GROWTH STOCKS:\n"
            for s in candidates[:10]:
                rg = s.get('revenue_growth', 0)
                eg = s.get('earnings_growth', 0)
                result += f"  {s['ticker']}: Rev +{rg*100:.0f}%, Earnings +{(eg or 0)*100:.0f}%\n"
                
        elif 'value' in prompt_lower or 'undervalued' in prompt_lower:
            # Value stocks (low P/E)
            candidates = [s for s in stock_data if s and s.get('pe_ratio') and 0 < s.get('pe_ratio', 999) < 15]
            candidates.sort(key=lambda x: x.get('pe_ratio', 999))
            result += "VALUE STOCKS (Low P/E):\n"
            for s in candidates[:10]:
                result += f"  {s['ticker']}: P/E {s.get('pe_ratio', 0):.1f}, Margin {(s.get('profit_margin') or 0)*100:.0f}%\n"
                
        elif 'penny' in prompt_lower or 'cheap' in prompt_lower:
            # Penny stocks
            candidates = [s for s in stock_data if s and s.get('price') and 0 < s.get('price', 999) < 5]
            candidates.sort(key=lambda x: x.get('price', 999))
            result += "PENNY STOCKS (<$5):\n"
            for s in candidates[:10]:
                result += f"  {s['ticker']}: ${s.get('price', 0):.2f}\n"
                
        elif 'insider' in prompt_lower:
            # Insider activity
            candidates = [s for s in stock_data if s and s.get('insider_signal') in ['BULLISH', 'STRONG_BUY']]
            result += "STOCKS WITH POSITIVE INSIDER ACTIVITY:\n"
            for s in candidates[:10]:
                result += f"  {s['ticker']}: {s.get('insider_signal')} (score: {s.get('insider_score', 0)})\n"
                
        elif 'tech' in prompt_lower or 'technology' in prompt_lower:
            # Tech stocks
            candidates = [s for s in stock_data if s and s.get('sector') == 'Technology']
            candidates.sort(key=lambda x: x.get('revenue_growth', 0) or 0, reverse=True)
            result += "TECHNOLOGY STOCKS:\n"
            for s in candidates[:10]:
                result += f"  {s['ticker']} ({s.get('industry', 'N/A')}): ${s.get('price', 0):.2f}\n"
                
        else:
            # General summary
            result += "ANALYSIS SUMMARY:\n"
            result += f"  Total stocks analyzed: {len(stock_data)}\n"
            valid_stocks = [s for s in stock_data if s]
            result += f"  With price data: {len([s for s in valid_stocks if s.get('price')])}\n"
            result += f"  With growth data: {len([s for s in valid_stocks if s.get('revenue_growth')])}\n"
            
            # Sector breakdown
            sectors = {}
            for s in valid_stocks:
                sector = s.get('sector', 'Unknown')
                sectors[sector] = sectors.get(sector, 0) + 1
            
            result += "\n  SECTORS:\n"
            for sector, count in sorted(sectors.items(), key=lambda x: x[1], reverse=True)[:8]:
                result += f"    {sector}: {count}\n"
        
        result += f"\n{'='*60}\n"
        result += "To enable AI insights, set OPENAI_API_KEY environment variable\n"
        result += "Or use: $env:OPENAI_API_KEY = 'your-key-here'\n"
        
        return result
    
    def ask(self, question: str) -> str:
        """
        Simple interface - just ask a question about your stocks
        
        Examples:
            analyst.ask("Which stocks have the highest short squeeze potential?")
            analyst.ask("Find undervalued tech stocks with growing revenue")
            analyst.ask("What are the riskiest positions in my data?")
        """
        print(f"\n🤖 Analyzing {len(list(self.cache_dir.glob('*.json')))} cached stocks...")
        print(f"📋 Question: {question}\n")
        
        response = self.query_ai(question)
        
        if response:
            # Save the insight
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            filename = self.results_dir / f"insight_{timestamp}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"Question: {question}\n")
                f.write(f"Date: {datetime.now()}\n")
                f.write("="*60 + "\n\n")
                f.write(response)
            
            print(response)
            print(f"\n💾 Saved to: {filename}")
            
        return response
    
    def quick_scan(self, focus: str = "opportunities"):
        """
        Quick focused scan using AI
        
        Args:
            focus: What to focus on - "opportunities", "risks", "momentum", "value"
        """
        prompts = {
            "opportunities": "Find the top 5 stocks with the best risk/reward setup for swing trading. Look for technical breakouts, improving fundamentals, or catalyst-driven plays.",
            "risks": "Identify stocks that look risky - high debt, declining revenue, or overextended valuations. Which should I avoid?",
            "momentum": "Which stocks show the strongest momentum? Look for volume surges, price breakouts, and improving trends.",
            "value": "Find undervalued stocks trading below their intrinsic value. Look for low P/E, strong balance sheets, and steady cash flow.",
            "squeeze": "Find short squeeze candidates - high short interest, low float, and recent price momentum."
        }
        
        question = prompts.get(focus, prompts["opportunities"])
        return self.ask(question)


# ============================================================
# PRESET QUESTIONS - Common analysis requests
# ============================================================

PRESET_QUESTIONS = {
    "daily_picks": "Give me today's top 3 stock picks based on the data. Explain why each is a good opportunity.",
    "short_squeeze": "Find stocks with high short interest that could squeeze. Look for SI > 15%, low float, and recent momentum.",
    "growth_plays": "Find high-growth stocks with revenue growth > 30% that are reasonably valued.",
    "turnarounds": "Find turnaround candidates - stocks that were down but showing signs of recovery.",
    "dividend": "Find stable dividend-paying stocks with good yield and sustainable payout ratios.",
    "sector_leaders": "Identify the strongest stock in each sector based on the data.",
    "risky_holds": "Which stocks in this data should I be careful about? Identify high-risk positions.",
    "breakouts": "Find stocks near their 52-week high that could break out further.",
    "oversold": "Find oversold stocks that might be ready to bounce.",
    "ai_picks": "If you were investing $10,000 in 3 stocks from this data, which would you choose and why?",
    "small_caps": "Find small-cap stocks under $1B market cap with strong growth and momentum.",
    "hidden_gems": "Find obscure, unknown stocks that most people haven't heard of but have breakout potential.",
    "decline_risk": "Which stocks in this data are most likely to decline? Look for warning signs.",
    "catalyst_plays": "Find stocks with upcoming catalysts - earnings, FDA approvals, product launches."
}


class SmartAnalyzer:
    """
    Enhanced analyzer that combines:
    - Real-time data fetching
    - Breakout detection
    - News/catalyst analysis  
    - Risk assessment
    - AI-powered insights
    """
    
    def __init__(self):
        self.ai = AIAnalyst()
        self.cache_dir = Path("cache")
        
    def analyze_stock_live(self, ticker):
        """Get comprehensive live analysis of a single stock"""
        import yfinance as yf
        from breakout_hunter import BreakoutHunter
        
        print(f"\n{'='*60}")
        print(f"  LIVE ANALYSIS: {ticker}")
        print(f"{'='*60}")
        
        hunter = BreakoutHunter()
        
        # Get all analyses
        result = hunter.full_analysis(ticker)
        
        # Format output
        print(f"\n📈 BREAKOUT POTENTIAL: {result.get('breakout', {}).get('breakout_score', 0)}/100")
        for sig in result.get('breakout', {}).get('signals', []):
            print(f"   ✓ {sig}")
        
        print(f"\n⚠️  RISK LEVEL: {result.get('risk', {}).get('risk_level', 'N/A')} ({result.get('risk', {}).get('risk_score', 0)}/100)")
        for rf in result.get('risk', {}).get('risk_factors', []):
            print(f"   • {rf}")
        
        print(f"\n📰 NEWS SENTIMENT: {result.get('news', {}).get('sentiment', {}).get('label', 'N/A')}")
        for news in result.get('news', {}).get('news', [])[:3]:
            print(f"   • {news.get('title', '')[:60]}...")
        
        print(f"\n🎯 RECOMMENDATION: {result.get('recommendation', 'N/A')}")
        print(f"   Net Score: {result.get('net_score', 0):.1f}")
        
        return result
    
    def find_breakouts(self, count=30):
        """Find breakout candidates from cached + live data"""
        from breakout_hunter import BreakoutHunter
        
        hunter = BreakoutHunter()
        return hunter.hunt(max_stocks=count)
    
    def ask_about_stock(self, ticker, question=None):
        """
        Ask AI a specific question about a stock
        Fetches live data first, then queries AI
        """
        # Get live data
        result = self.analyze_stock_live(ticker)
        
        if question and self.ai.api_key:
            # Build context from analysis
            context = f"""
Stock: {ticker}
Current Price: ${result.get('breakout', {}).get('price', 'N/A')}
Breakout Score: {result.get('breakout', {}).get('breakout_score', 0)}/100
Risk Score: {result.get('risk', {}).get('risk_score', 0)}/100
Risk Level: {result.get('risk', {}).get('risk_level', 'N/A')}
News Sentiment: {result.get('news', {}).get('sentiment', {}).get('label', 'N/A')}
Recommendation: {result.get('recommendation', 'N/A')}

Breakout Signals: {', '.join(result.get('breakout', {}).get('signals', []))}
Risk Factors: {', '.join(result.get('risk', {}).get('risk_factors', []))}
Catalysts: {', '.join(result.get('breakout', {}).get('catalysts', []))}
"""
            
            full_prompt = f"""Based on this analysis of {ticker}:

{context}

User Question: {question}

Provide a specific, actionable answer."""
            
            response = self.ai.query_ai(full_prompt, [])
            if response:
                print(f"\n🤖 AI INSIGHT:\n{response}")
            
        return result


def main():
    """Interactive AI Analyst"""
    print("\n" + "="*60)
    print(" " * 15 + "AI STOCK ANALYST")
    print("="*60)
    
    analyst = AIAnalyst()
    
    # Check for API key
    if not analyst.api_key:
        print("\n⚠️  No AI API key found. Using local analysis only.")
        print("   Set OPENAI_API_KEY for AI-powered insights.\n")
    else:
        print(f"\n✓ Using AI model: {analyst.model}")
    
    # Show cached stock count
    cached_count = len(list(analyst.cache_dir.glob("*.json")))
    print(f"✓ Found {cached_count} cached stocks\n")
    
    # Show preset options
    print("PRESET ANALYSES:")
    print("-" * 40)
    for i, (key, question) in enumerate(PRESET_QUESTIONS.items(), 1):
        print(f"  {i}. {key}")
    
    print(f"\nOr type your own question.\n")
    print("Examples:")
    print("  - Find short squeeze candidates")
    print("  - Which stocks have the best momentum?")
    print("  - Find undervalued tech stocks")
    print()
    
    while True:
        try:
            user_input = input("Ask (or 'quit'): ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            
            # Check if it's a preset number
            if user_input.isdigit():
                idx = int(user_input) - 1
                keys = list(PRESET_QUESTIONS.keys())
                if 0 <= idx < len(keys):
                    question = PRESET_QUESTIONS[keys[idx]]
                    print(f"\n📊 Running: {keys[idx]}")
                    analyst.ask(question)
                else:
                    print("Invalid preset number")
            # Check if it's a preset name
            elif user_input.lower() in PRESET_QUESTIONS:
                question = PRESET_QUESTIONS[user_input.lower()]
                analyst.ask(question)
            # Custom question
            elif user_input:
                analyst.ask(user_input)
            
            print()
            
        except KeyboardInterrupt:
            break
    
    print("\nGoodbye!")


if __name__ == "__main__":
    main()
