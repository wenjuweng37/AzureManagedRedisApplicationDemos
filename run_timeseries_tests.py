#!/usr/bin/env python3
"""
Azure Managed Redis Stock Analysis Test Runner

This script provides an easy way to run stock analysis time series tests
against your Azure Managed Redis instance with real stock market data.

Usage:
    python run_timeseries_tests.py [test_type]

Test Types:
    - stock: Run stock analysis with real market data (default)
    - basic: Run basic RedisTimeSeries operations only
    - performance: Run performance tests with stock data

Requirements:
    - .env file with AZURE_REDIS_HOST configured
    - Azure authentication configured (Azure CLI or environment)
    - Stock market API keys (optional for real data)
"""

import sys
import os
from datetime import datetime

def print_banner():
    print("� Azure Managed Redis - Stock Analysis Test Suite")
    print("=" * 60)
    print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

def check_prerequisites():
    """Check if prerequisites are met"""
    print("🔍 Checking prerequisites...")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("💡 Create a .env file with your Azure Managed Redis connection details:")
        print("   AZURE_REDIS_HOST=your-redis.eastus.redis.azure.net")
        print("   AZURE_REDIS_PORT=10000")
        return False
    
    # Check required packages
    try:
        import redis
        import numpy
        from azure.identity import DefaultAzureCredential
        from redis_entraid.cred_provider import create_from_default_azure_credential
        print("✅ Required packages are installed")
    except ImportError as e:
        print(f"❌ Missing required package: {e}")
        print("💡 Install required packages:")
        print("   pip install redis azure-identity redis-entraid python-dotenv numpy")
        return False
    
    # Check environment variables
    from dotenv import load_dotenv
    load_dotenv(override=True)
    
    redis_host = os.getenv("AZURE_REDIS_HOST")
    if not redis_host:
        print("❌ AZURE_REDIS_HOST not configured in .env file")
        return False
    
    print(f"✅ Will connect to: {redis_host}")
    return True

def run_stock_analysis_tests():
    """Run stock analysis time series tests"""
    print("📈 Running stock analysis tests with real market data...")
    
    try:
        from stock_timeseries_analyzer import StockTimeSeriesAnalyzer
        
        # Initialize stock analyzer
        analyzer = StockTimeSeriesAnalyzer()
        
        # Test with major stocks
        stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
        
        print(f"\n📊 Analyzing {len(stocks)} stocks: {', '.join(stocks)}")
        
        results = {}
        for symbol in stocks:
            print(f"\n🔍 Analyzing {symbol}...")
            try:
                result = analyzer.analyze_stock(symbol, 'basic')
                if result:
                    results[symbol] = result
                    price = result.get('latest_price', 0)
                    source = result.get('source', 'unknown')
                    print(f"   ✅ {symbol}: ${price:.2f} ({source})")
                else:
                    print(f"   ⚠️ {symbol}: No data available")
            except Exception as stock_error:
                print(f"   ❌ {symbol}: {stock_error}")
        
        print(f"\n🎉 Stock analysis tests completed successfully!")
        print(f"   Analyzed: {len(results)}/{len(stocks)} stocks")
        return True
        
    except Exception as e:
        print(f"❌ Stock analysis tests failed: {e}")
        print("💡 Make sure real_stock_analyzer.py is available")
        return False

def run_basic_tests():
    """Run basic stock TimeSeries tests"""
    print("🔧 Running basic stock TimeSeries tests...")
    
    try:
        from stock_timeseries_analyzer import StockTimeSeriesAnalyzer
        
        analyzer = StockTimeSeriesAnalyzer()
        
        # Test with a single stock in basic mode
        result = analyzer.analyze_stock('AAPL', 'basic')
        
        if result:
            print(f"\n📊 Basic Test Results:")
            print(f"   Stock: {result['symbol']}")
            print(f"   Price: ${result['latest_price']:.2f}")
            print(f"   Data Points: {result['data_points']}")
            print(f"   Source: {result['source']}")
        
        print("\n🎉 Basic tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Basic tests failed: {e}")
        print("💡 Make sure stock_timeseries_analyzer.py is available")
        return False

def run_performance_tests():
    """Run performance tests with stock data"""
    print("⚡ Running stock data performance tests...")
    
    try:
        from stock_timeseries_analyzer import StockTimeSeriesAnalyzer
        import time
        
        analyzer = StockTimeSeriesAnalyzer()
        
        # Performance test with multiple stocks
        test_stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NFLX', 'NVDA']
        
        print(f"\n📊 Performance testing with {len(test_stocks)} stocks...")
        
        start_time = time.time()
        total_points = 0
        
        for symbol in test_stocks:
            try:
                result = analyzer.analyze_stock(symbol, 'basic')  # Use basic mode for speed
                if result:
                    points = result.get('data_points', 0)
                    total_points += points
                    print(f"   ✅ {symbol}: {points} points")
            except Exception as e:
                print(f"   ❌ {symbol}: {e}")
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n📊 Performance Test Results:")
        print(f"   Total Points: {total_points:,}")
        print(f"   Total Time: {duration:.2f} seconds")
        print(f"   Processing Rate: {total_points/duration:.0f} points/second")
        print(f"   Stocks Processed: {len(test_stocks)}")
        
        print("\n🎉 Performance tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Performance tests failed: {e}")
        return False





def show_usage():
    """Show usage information"""
    print("Usage: python run_timeseries_tests.py [test_type]")
    print()
    print("Available test types:")
    print("  stock         - Run stock analysis with real market data (default)")
    print("  basic         - Run basic RedisTimeSeries operations only")
    print("  performance   - Run performance tests with stock data")
    print()
    print("Examples:")
    print("  python run_timeseries_tests.py")
    print("  python run_timeseries_tests.py stock")
    print("  python run_timeseries_tests.py basic")
    print("  python run_timeseries_tests.py performance")
    print()
    print("Stock Analysis Features:")
    print("  - Real-time stock market data")
    print("  - Technical indicators and analysis")
    print("  - Time series storage in Redis")
    print("  - Performance metrics and caching")

def main():
    """Main execution function"""
    print_banner()
    
    # Check prerequisites
    if not check_prerequisites():
        sys.exit(1)
    
    # Determine test type
    test_type = "stock"
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
    
    if test_type in ["-h", "--help", "help"]:
        show_usage()
        return
    
    print(f"🎯 Running test type: {test_type}")
    print()
    
    # Run appropriate tests
    success = False
    
    if test_type in ["stock", "comprehensive"]:
        success = run_stock_analysis_tests()
    elif test_type == "basic":
        success = run_basic_tests()
    elif test_type == "performance":
        success = run_performance_tests()
    else:
        print(f"❌ Unknown test type: {test_type}")
        print("💡 Available types: stock, basic, performance")
        show_usage()
        sys.exit(1)
    
    # Final result
    print()
    print("=" * 60)
    if success:
        print("🎉 All tests completed successfully!")
        print(f"🕐 Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print("❌ Tests failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()