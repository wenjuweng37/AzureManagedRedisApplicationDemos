#!/usr/bin/env python3
"""
🚀 Azure Managed Redis - Consolidated Stock Time Series Analyzer

This comprehensive script combines all time series functionality focused on stock market analysis.
It provides real stock data analysis, Redis TimeSeries storage, and advanced analytics.

Features:
- Real-time stock market data from multiple APIs
- Redis TimeSeries data storage and retrieval
- Technical indicators and trend analysis
- Performance metrics and caching
- Interactive analysis modes

Requirements:
- Azure Managed Redis with RedisTimeSeries module
- .env file with connection details
- Optional: Stock market API keys for real data

Usage:
    python stock_timeseries_analyzer.py [symbol] [mode]
    
Examples:
    python stock_timeseries_analyzer.py AAPL            # Analyze Apple stock
    python stock_timeseries_analyzer.py MSFT      # Basic analysis mode
    python stock_timeseries_analyzer.py GOOGL full     # Full analysis with indicators
    python stock_timeseries_analyzer.py --demo         # Demo mode with multiple stocks
    python stock_timeseries_analyzer.py --interactive  # Interactive mode
"""

import os
import sys
import redis
import json
import requests
import time
import random
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv
import warnings
warnings.filterwarnings('ignore')

# Load environment variables
load_dotenv(override=True)

class StockTimeSeriesAnalyzer:
    """
    Consolidated Stock Market Time Series Analyzer
    Combines real data fetching, Redis TimeSeries storage, and comprehensive analysis
    """
    
    def __init__(self):
        """Initialize connection to Azure Managed Redis"""
        self.redis_host = os.getenv("AZURE_REDIS_HOST")
        self.redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))
        self.alpha_vantage_key = os.getenv("ALPHA_VANTAGE_API_KEY")
        self.polygon_key = os.getenv("POLYGON_API_KEY")
        self.finnhub_key = os.getenv("FINNHUB_API_KEY")
        
        # Connect to Azure Managed Redis
        credential_provider = create_from_default_azure_credential(
            ("https://redis.azure.com/.default",)
        )
        
        self.redis_client = redis.Redis(
            host=self.redis_host,
            port=self.redis_port,
            ssl=True,
            decode_responses=True,
            credential_provider=credential_provider,
            socket_timeout=30,
            socket_connect_timeout=30,
            retry_on_timeout=True
        )
        
        print(f"🔌 Connected to Azure Managed Redis: {self.redis_host}:{self.redis_port}")
        self.verify_setup()
    
    def verify_setup(self):
        """Verify Redis connection and TimeSeries module"""
        try:
            # Test connection
            result = self.redis_client.ping()
            print(f"✅ Redis connection verified: {result}")
            
            # Check RedisTimeSeries module
            modules = self.redis_client.execute_command("MODULE", "LIST")
            timeseries_available = any("timeseries" in str(module).lower() for module in modules)
            
            if timeseries_available:
                print("✅ RedisTimeSeries module is available")
            else:
                print("❌ RedisTimeSeries module not found!")
                print("Available modules:", modules)
                raise Exception("RedisTimeSeries module is required")
                
            # Check API keys
            api_count = sum([bool(self.alpha_vantage_key), bool(self.polygon_key), bool(self.finnhub_key)])
            if api_count > 0:
                print(f"✅ {api_count} stock market API key(s) configured")
            else:
                print("⚠️ No stock market API keys found - will use demo data")
                
        except Exception as e:
            print(f"❌ Setup verification failed: {e}")
            raise
    
    def fetch_real_stock_data(self, symbol: str, days: int = 30) -> List[Dict]:
        """Fetch real stock data from multiple sources with fallback"""
        print(f"📡 Fetching real data for {symbol} ({days} days)...")
        
        # Try Alpha Vantage first
        if self.alpha_vantage_key:
            try:
                return self._fetch_alpha_vantage_data(symbol, days)
            except Exception as e:
                print(f"❌ Alpha Vantage failed: {e}")
        
        # Try Polygon.io
        if self.polygon_key:
            try:
                return self._fetch_polygon_data(symbol, days)
            except Exception as e:
                print(f"❌ Polygon.io failed: {e}")
        
        # Try Finnhub
        if self.finnhub_key:
            try:
                return self._fetch_finnhub_data(symbol, days)
            except Exception as e:
                print(f"❌ Finnhub failed: {e}")
        
        # Try free Yahoo Finance alternative
        try:
            return self._fetch_yahoo_data(symbol, days)
        except Exception as e:
            print(f"❌ Yahoo Finance fallback failed: {e}")
        
        print("⚠️ All real data sources failed, using demo data")
        return self._generate_demo_data(symbol, days)
    
    def _fetch_alpha_vantage_data(self, symbol: str, days: int) -> List[Dict]:
        """Fetch data from Alpha Vantage API"""
        url = f"https://www.alphavantage.co/query"
        params = {
            'function': 'TIME_SERIES_DAILY',
            'symbol': symbol,
            'apikey': self.alpha_vantage_key,
            'outputsize': 'compact'
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if 'Time Series (Daily)' not in data:
            raise Exception(f"Invalid response: {data.get('Error Message', 'Unknown error')}")
        
        time_series = data['Time Series (Daily)']
        stock_data = []
        
        for date_str, values in list(time_series.items())[:days]:
            stock_data.append({
                'date': date_str,
                'timestamp': int(datetime.strptime(date_str, '%Y-%m-%d').timestamp() * 1000),
                'open': float(values['1. open']),
                'high': float(values['2. high']),
                'low': float(values['3. low']),
                'close': float(values['4. close']),
                'volume': int(values['5. volume']),
                'source': 'Alpha Vantage'
            })
        
        print(f"✅ Fetched {len(stock_data)} data points from Alpha Vantage")
        return stock_data
    
    def _fetch_polygon_data(self, symbol: str, days: int) -> List[Dict]:
        """Fetch data from Polygon.io API"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        url = f"https://api.polygon.io/v2/aggs/ticker/{symbol}/range/1/day/{start_date.strftime('%Y-%m-%d')}/{end_date.strftime('%Y-%m-%d')}"
        headers = {'Authorization': f'Bearer {self.polygon_key}'}
        
        response = requests.get(url, headers=headers, timeout=10)
        data = response.json()
        
        if data.get('status') != 'OK':
            raise Exception(f"Polygon API error: {data.get('error', 'Unknown error')}")
        
        stock_data = []
        for result in data.get('results', []):
            dt = datetime.fromtimestamp(result['t'] / 1000)
            stock_data.append({
                'date': dt.strftime('%Y-%m-%d'),
                'timestamp': result['t'],
                'open': result['o'],
                'high': result['h'],
                'low': result['l'],
                'close': result['c'],
                'volume': result['v'],
                'source': 'Polygon.io'
            })
        
        print(f"✅ Fetched {len(stock_data)} data points from Polygon.io")
        return stock_data
    
    def _fetch_finnhub_data(self, symbol: str, days: int) -> List[Dict]:
        """Fetch data from Finnhub API"""
        end_time = int(datetime.now().timestamp())
        start_time = int((datetime.now() - timedelta(days=days)).timestamp())
        
        url = f"https://finnhub.io/api/v1/stock/candle"
        params = {
            'symbol': symbol,
            'resolution': 'D',
            'from': start_time,
            'to': end_time,
            'token': self.finnhub_key
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('s') != 'ok':
            raise Exception(f"Finnhub API error: {data.get('s', 'Unknown error')}")
        
        stock_data = []
        for i in range(len(data['t'])):
            dt = datetime.fromtimestamp(data['t'][i])
            stock_data.append({
                'date': dt.strftime('%Y-%m-%d'),
                'timestamp': data['t'][i] * 1000,
                'open': data['o'][i],
                'high': data['h'][i],
                'low': data['l'][i],
                'close': data['c'][i],
                'volume': data['v'][i],
                'source': 'Finnhub'
            })
        
        print(f"✅ Fetched {len(stock_data)} data points from Finnhub")
        return stock_data
    
    def _fetch_yahoo_data(self, symbol: str, days: int) -> List[Dict]:
        """Fetch data from Yahoo Finance (free alternative)"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=f"{days}d")
            
            stock_data = []
            for date, row in hist.iterrows():
                stock_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'timestamp': int(date.timestamp() * 1000),
                    'open': float(row['Open']),
                    'high': float(row['High']),
                    'low': float(row['Low']),
                    'close': float(row['Close']),
                    'volume': int(row['Volume']),
                    'source': 'Yahoo Finance'
                })
            
            print(f"✅ Fetched {len(stock_data)} data points from Yahoo Finance")
            return stock_data
            
        except ImportError:
            print("📦 yfinance not installed, trying manual Yahoo fetch...")
            # Fallback to manual Yahoo Finance API
            raise Exception("Yahoo Finance fallback not implemented")
    
    def _generate_demo_data(self, symbol: str, days: int) -> List[Dict]:
        """Generate realistic demo stock data"""
        print(f"🎭 Generating demo data for {symbol}")
        
        # Base prices for different stocks
        base_prices = {
            'AAPL': 175.0, 'MSFT': 335.0, 'GOOGL': 138.0, 'AMZN': 127.0,
            'TSLA': 240.0, 'META': 308.0, 'NFLX': 445.0, 'NVDA': 430.0
        }
        base_price = base_prices.get(symbol, 150.0)
        
        stock_data = []
        current_price = base_price
        
        for i in range(days):
            date = datetime.now() - timedelta(days=days-i-1)
            
            # Generate realistic daily changes
            daily_change = random.uniform(-0.05, 0.05)  # ±5% daily change
            current_price *= (1 + daily_change)
            
            # Generate OHLC data
            high = current_price * random.uniform(1.01, 1.05)
            low = current_price * random.uniform(0.95, 0.99)
            open_price = random.uniform(low, high)
            close_price = current_price
            volume = random.randint(1000000, 10000000)
            
            stock_data.append({
                'date': date.strftime('%Y-%m-%d'),
                'timestamp': int(date.timestamp() * 1000),
                'open': round(open_price, 2),
                'high': round(high, 2),
                'low': round(low, 2),
                'close': round(close_price, 2),
                'volume': volume,
                'source': 'Demo Data'
            })
        
        print(f"✅ Generated {len(stock_data)} demo data points")
        return stock_data
    
    def store_in_timeseries(self, symbol: str, stock_data: List[Dict]) -> bool:
        """Store stock data in Redis TimeSeries"""
        print(f"💾 Storing {symbol} data in Redis TimeSeries...")
        
        try:
            # Create time series for each metric
            metrics = ['close', 'high', 'low', 'volume']
            
            for metric in metrics:
                ts_key = f"stock:{symbol}:{metric}"
                
                # Delete existing series
                self.redis_client.delete(ts_key)
                
                # Create new time series with labels
                self.redis_client.execute_command(
                    "TS.CREATE", ts_key,
                    "RETENTION", 86400000 * 365,  # 1 year retention
                    "LABELS", "symbol", symbol, "metric", metric, "source", "stock_analyzer"
                )
                
                # Add data points
                for data_point in stock_data:
                    value = data_point[metric]
                    timestamp = data_point['timestamp']
                    self.redis_client.execute_command("TS.ADD", ts_key, timestamp, value)
                
                print(f"✅ Stored {len(stock_data)} points for {symbol}:{metric}")
            
            # Store metadata
            metadata_key = f"stock:{symbol}:metadata"
            metadata = {
                'symbol': symbol,
                'last_updated': datetime.now().isoformat(),
                'data_points': len(stock_data),
                'date_range': f"{stock_data[0]['date']} to {stock_data[-1]['date']}",
                'source': stock_data[0]['source'] if stock_data else 'unknown'
            }
            self.redis_client.setex(metadata_key, 86400, json.dumps(metadata))
            
            return True
            
        except Exception as e:
            print(f"❌ Error storing time series data: {e}")
            return False
    
    def calculate_technical_indicators(self, stock_data: List[Dict]) -> Dict:
        """Calculate technical indicators"""
        if len(stock_data) < 20:
            return {}
        
        prices = [d['close'] for d in stock_data]
        volumes = [d['volume'] for d in stock_data]
        
        indicators = {}
        
        # Simple Moving Averages
        if len(prices) >= 5:
            indicators['sma_5'] = sum(prices[-5:]) / 5
        if len(prices) >= 10:
            indicators['sma_10'] = sum(prices[-10:]) / 10
        if len(prices) >= 20:
            indicators['sma_20'] = sum(prices[-20:]) / 20
        
        # Price changes
        indicators['price_change'] = prices[-1] - prices[-2] if len(prices) >= 2 else 0
        indicators['price_change_pct'] = (indicators['price_change'] / prices[-2] * 100) if len(prices) >= 2 and prices[-2] != 0 else 0
        
        # Volatility (standard deviation of returns)
        if len(prices) >= 10:
            returns = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(1, len(prices))]
            indicators['volatility'] = np.std(returns) * 100
        
        # Volume analysis
        indicators['avg_volume'] = sum(volumes) / len(volumes)
        indicators['volume_ratio'] = volumes[-1] / indicators['avg_volume'] if indicators['avg_volume'] > 0 else 0
        
        # Support and Resistance levels
        highs = [d['high'] for d in stock_data[-10:]]
        lows = [d['low'] for d in stock_data[-10:]]
        indicators['resistance_level'] = max(highs)
        indicators['support_level'] = min(lows)
        
        return indicators
    
    def analyze_stock(self, symbol: str, mode: str = 'full') -> Dict:
        """Comprehensive stock analysis"""
        print(f"\n📊 Analyzing {symbol.upper()} - Mode: {mode}")
        print("=" * 60)
        
        start_time = time.time()
        
        # Fetch stock data
        days = 30 if mode == 'basic' else 90
        stock_data = self.fetch_real_stock_data(symbol.upper(), days)
        
        if not stock_data:
            print(f"❌ No data available for {symbol}")
            return {}
        
        # Store in Redis TimeSeries
        if not self.store_in_timeseries(symbol.upper(), stock_data):
            print("⚠️ Failed to store in TimeSeries, continuing with analysis...")
        
        # Sort data by date to ensure proper chronological order (newest first)
        stock_data.sort(key=lambda x: x['date'], reverse=True)
        
        # Basic analysis - get both latest and historical data
        latest = stock_data[0]  # Newest data point
        oldest = stock_data[-1]  # Oldest data point (90 days ago)
        
        analysis = {
            'symbol': symbol.upper(),
            'latest_price': latest['close'],
            'latest_date': latest['date'],
            'historical_price': oldest['close'],
            'historical_date': oldest['date'],
            'data_points': len(stock_data),
            'date_range': f"{oldest['date']} to {latest['date']}",
            'source': latest['source']
        }
        
        # Technical indicators (if full mode)
        if mode == 'full':
            indicators = self.calculate_technical_indicators(stock_data)
            analysis['indicators'] = indicators
        
        # Performance metrics
        analysis_time = time.time() - start_time
        analysis['performance'] = {
            'analysis_time': round(analysis_time, 2),
            'data_points_per_second': round(len(stock_data) / analysis_time, 2)
        }
        
        # Display results
        self.display_analysis(analysis)
        
        return analysis
    
    def display_analysis(self, analysis: Dict):
        """Display analysis results"""
        print(f"\n📈 Analysis Results for {analysis['symbol']}")
        print("=" * 50)
        print(f"💰 Latest Price: ${analysis['latest_price']:.2f} ({analysis['latest_date']})")
        print(f"� Historical Price: ${analysis['historical_price']:.2f} ({analysis['historical_date']})")
        
        # Calculate price change over the period
        price_change = analysis['latest_price'] - analysis['historical_price']
        price_change_pct = (price_change / analysis['historical_price']) * 100
        change_emoji = "📈" if price_change > 0 else "📉" if price_change < 0 else "➡️"
        
        print(f"{change_emoji} Period Change: ${price_change:+.2f} ({price_change_pct:+.1f}%)")
        print(f"📊 Data Points: {analysis['data_points']}")
        print(f"📡 Source: {analysis['source']}")
        print(f"📅 Period: {analysis['date_range']}")
        
        if 'indicators' in analysis:
            indicators = analysis['indicators']
            print(f"\n📊 Technical Indicators:")
            
            if 'sma_5' in indicators:
                print(f"   📈 SMA(5): ${indicators['sma_5']:.2f}")
            if 'sma_10' in indicators:
                print(f"   📈 SMA(10): ${indicators['sma_10']:.2f}")
            if 'sma_20' in indicators:
                print(f"   📈 SMA(20): ${indicators['sma_20']:.2f}")
            
            if 'price_change' in indicators:
                change = indicators['price_change']
                change_pct = indicators['price_change_pct']
                trend = "📈" if change > 0 else "📉" if change < 0 else "➡️"
                print(f"   {trend} Change: ${change:+.2f} ({change_pct:+.1f}%)")
            
            if 'volatility' in indicators:
                print(f"   🌊 Volatility: {indicators['volatility']:.2f}%")
            
            if 'volume_ratio' in indicators:
                vol_trend = "📈" if indicators['volume_ratio'] > 1.2 else "📉" if indicators['volume_ratio'] < 0.8 else "➡️"
                print(f"   {vol_trend} Volume Ratio: {indicators['volume_ratio']:.2f}x")
            
            if 'support_level' in indicators and 'resistance_level' in indicators:
                print(f"   🔽 Support: ${indicators['support_level']:.2f}")
                print(f"   🔼 Resistance: ${indicators['resistance_level']:.2f}")
        
        if 'performance' in analysis:
            perf = analysis['performance']
            print(f"\n⚡ Performance:")
            print(f"   Analysis Time: {perf['analysis_time']}s")
            print(f"   Processing Rate: {perf['data_points_per_second']:.0f} points/sec")
    
    def demo_mode(self):
        """Run demo mode with multiple stocks"""
        print("\n🎭 Demo Mode - Analyzing Multiple Stocks")
        print("=" * 60)
        
        stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
        results = {}
        
        for symbol in stocks:
            try:
                result = self.analyze_stock(symbol, 'basic')
                results[symbol] = result
                time.sleep(1)  # Rate limiting
            except Exception as e:
                print(f"❌ Error analyzing {symbol}: {e}")
        
        # Summary
        print(f"\n📊 Demo Summary")
        print("=" * 30)
        for symbol, data in results.items():
            if data:
                price = data.get('latest_price', 0)
                source = data.get('source', 'unknown')
                print(f"{symbol}: ${price:.2f} ({source})")
        
        return results
    
    def interactive_mode(self):
        """Interactive analysis mode"""
        print("\n🔍 Interactive Stock Analysis Mode")
        print("=" * 50)
        print("Commands:")
        print("  analyze <symbol> [mode]  - Analyze a stock (basic/full)")
        print("  list                     - List available TimeSeries")
        print("  demo                     - Run demo mode")
        print("  help                     - Show this help")
        print("  quit/exit                - Exit interactive mode")
        print("=" * 50)
        
        while True:
            try:
                command = input("\n📊 Enter command: ").strip().lower()
                
                if command in ['quit', 'exit', 'q']:
                    print("👋 Goodbye!")
                    break
                    
                elif command == 'help':
                    print("\nAvailable commands:")
                    print("  analyze AAPL, analyze MSFT full, demo, list, help, quit")
                    
                elif command == 'demo':
                    self.demo_mode()
                    
                elif command == 'list':
                    self.list_timeseries_keys()
                    
                elif command.startswith('analyze '):
                    parts = command.split()
                    if len(parts) >= 2:
                        symbol = parts[1].upper()
                        mode = parts[2] if len(parts) > 2 else 'full'
                        self.analyze_stock(symbol, mode)
                    else:
                        print("Usage: analyze <symbol> [mode]")
                        
                else:
                    print("Unknown command. Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
    
    def list_timeseries_keys(self):
        """List all stock TimeSeries keys"""
        try:
            keys = self.redis_client.keys("stock:*")
            if not keys:
                print("No stock TimeSeries found")
                return
            
            # Group by symbol
            symbols = {}
            for key in keys:
                parts = key.split(':')
                if len(parts) >= 2:
                    symbol = parts[1]
                    if symbol not in symbols:
                        symbols[symbol] = []
                    symbols[symbol].append(key)
            
            print(f"\n📊 Found TimeSeries for {len(symbols)} stocks:")
            for symbol, symbol_keys in sorted(symbols.items()):
                print(f"   {symbol}: {len(symbol_keys)} metrics")
                for key in sorted(symbol_keys):
                    if ':metadata' not in key:
                        try:
                            latest = self.redis_client.execute_command("TS.GET", key)
                            if latest:
                                timestamp, value = latest
                                dt = datetime.fromtimestamp(timestamp / 1000)
                                print(f"      {key} (latest: {value} @ {dt.strftime('%m-%d %H:%M')})")
                            else:
                                print(f"      {key} (no data)")
                        except:
                            print(f"      {key}")
        
        except Exception as e:
            print(f"❌ Error listing TimeSeries: {e}")

def show_usage():
    """Show usage information"""
    print("Usage: python stock_timeseries_analyzer.py [symbol] [mode] [options]")
    print()
    print("Arguments:")
    print("  symbol    - Stock symbol (e.g., AAPL, MSFT, GOOGL)")
    print("  mode      - Analysis mode: basic, full (default: full)")
    print()
    print("Options:")
    print("  --demo        - Run demo mode with multiple stocks")
    print("  --interactive - Start interactive mode")
    print("  --help        - Show this help")
    print()
    print("Examples:")
    print("  python stock_timeseries_analyzer.py AAPL")
    print("  python stock_timeseries_analyzer.py MSFT basic")
    print("  python stock_timeseries_analyzer.py GOOGL full")
    print("  python stock_timeseries_analyzer.py --demo")
    print("  python stock_timeseries_analyzer.py --interactive")

def main():
    """Main execution function"""
    print("🚀 Azure Managed Redis - Stock TimeSeries Analyzer")
    print("=" * 60)
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        arg1 = sys.argv[1].lower()
        
        if arg1 in ['-h', '--help', 'help']:
            show_usage()
            return
        elif arg1 == '--demo':
            analyzer = StockTimeSeriesAnalyzer()
            analyzer.demo_mode()
            return
        elif arg1 == '--interactive':
            analyzer = StockTimeSeriesAnalyzer()
            analyzer.interactive_mode()
            return
    
    # Initialize analyzer
    try:
        analyzer = StockTimeSeriesAnalyzer()
    except Exception as e:
        print(f"❌ Failed to initialize analyzer: {e}")
        sys.exit(1)
    
    # Single stock analysis
    if len(sys.argv) >= 2 and not sys.argv[1].startswith('--'):
        symbol = sys.argv[1].upper()
        mode = sys.argv[2].lower() if len(sys.argv) > 2 else 'full'
        
        if mode not in ['basic', 'full']:
            print(f"❌ Invalid mode: {mode}. Use 'basic' or 'full'")
            sys.exit(1)
        
        analyzer.analyze_stock(symbol, mode)
    else:
        # Default to interactive mode
        analyzer.interactive_mode()

if __name__ == "__main__":
    main()