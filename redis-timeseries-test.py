import os
import redis
import time
import json
import random
import requests
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple, Optional
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

class AMRTimeSeriesTest:
    """
    Comprehensive time series testing for Azure Managed Redis
    Tests RedisTimeSeries module capabilities and performance
    """
    
    def __init__(self):
        """Initialize connection to Azure Managed Redis"""
        self.redis_host = os.getenv("AZURE_REDIS_HOST")
        self.redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))
        
        # Create credential provider for Azure Entra ID auth
        credential_provider = create_from_default_azure_credential(
            ("https://redis.azure.com/.default",)
        )
        
        # Connect to Azure Managed Redis
        self.redis_client = redis.Redis(
            host=self.redis_host,
            port=self.redis_port,
            ssl=True,
            decode_responses=True,
            credential_provider=credential_provider,
            socket_timeout=30,
            socket_connect_timeout=30
        )
        
        print(f"🔌 Connecting to Azure Managed Redis: {self.redis_host}:{self.redis_port}")
        self.verify_connection()
        self.check_timeseries_module()
    
    def verify_connection(self):
        """Verify Redis connection"""
        try:
            ping_result = self.redis_client.ping()
            print(f"✅ Redis connection successful: {ping_result}")
        except Exception as e:
            print(f"❌ Redis connection failed: {e}")
            raise
    
    def check_timeseries_module(self):
        """Check if RedisTimeSeries module is available"""
        try:
            modules = self.redis_client.execute_command("MODULE", "LIST")
            timeseries_available = any("timeseries" in str(module).lower() for module in modules)
            
            if timeseries_available:
                print("✅ RedisTimeSeries module is available")
                return True
            else:
                print("⚠️  RedisTimeSeries module not found")
                print("📋 Available modules:", modules)
                print("💡 Will use alternative Redis data structures for time series")
                return False
        except Exception as e:
            print(f"❌ Error checking modules: {e}")
            return False
    
    def cleanup_test_data(self):
        """Clean up test data before starting"""
        print("🧹 Cleaning up existing test data...")
        
        # Delete test keys
        test_patterns = [
            "ts:sensor:*",
            "ts:cpu:*", 
            "ts:memory:*",
            "ts:stock:*",
            "ts:weather:*",
            "ts:aggregated:*"
        ]
        
        for pattern in test_patterns:
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
                print(f"🗑️  Deleted {len(keys)} keys matching {pattern}")
    
    # ===============================================
    # Test Scenario 1: IoT Sensor Data
    # ===============================================
    
    def test_iot_sensor_data(self, duration_minutes: int = 5):
        """Test IoT sensor data time series"""
        print("\n🌡️  Test Scenario 1: IoT Sensor Data")
        print("=" * 50)
        
        # Sensor configurations
        sensors = {
            "ts:sensor:temperature:office": {"min": 18.0, "max": 26.0, "unit": "°C"},
            "ts:sensor:humidity:office": {"min": 30.0, "max": 70.0, "unit": "%"},
            "ts:sensor:temperature:warehouse": {"min": 15.0, "max": 30.0, "unit": "°C"},
            "ts:sensor:humidity:warehouse": {"min": 20.0, "max": 80.0, "unit": "%"},
            "ts:sensor:pressure:pump1": {"min": 1.0, "max": 5.0, "unit": "bar"},
            "ts:sensor:vibration:motor1": {"min": 0.1, "max": 2.0, "unit": "mm/s"}
        }
        
        print(f"📊 Simulating {len(sensors)} sensors for {duration_minutes} minutes...")
        
        start_time = datetime.now()
        end_time = start_time + timedelta(minutes=duration_minutes)
        data_points = []
        
        # Create time series with metadata
        for sensor_key, config in sensors.items():
            try:
                # Try RedisTimeSeries commands first
                self.redis_client.execute_command(
                    "TS.CREATE", sensor_key,
                    "LABELS", "type", "sensor", "unit", config["unit"]
                )
                print(f"✅ Created TimeSeries: {sensor_key}")
            except Exception as e:
                # Fallback: Use sorted sets for time series
                print(f"⚠️  Using sorted set fallback for {sensor_key}: {e}")
        
        # Generate and insert data points
        current_time = start_time
        interval_seconds = 10  # Data point every 10 seconds
        
        while current_time < end_time:
            timestamp = int(current_time.timestamp() * 1000)  # Milliseconds
            
            for sensor_key, config in sensors.items():
                # Generate realistic sensor data with some noise
                base_value = (config["min"] + config["max"]) / 2
                noise = random.uniform(-0.1, 0.1) * (config["max"] - config["min"])
                value = base_value + noise
                
                # Add some realistic patterns
                if "temperature" in sensor_key:
                    # Temperature varies by time of day
                    hour_factor = np.sin(2 * np.pi * current_time.hour / 24)
                    value += hour_factor * 2
                elif "humidity" in sensor_key:
                    # Humidity inversely related to temperature
                    hour_factor = -np.sin(2 * np.pi * current_time.hour / 24)
                    value += hour_factor * 5
                
                # Ensure value stays within bounds
                value = max(config["min"], min(config["max"], value))
                
                try:
                    # Try RedisTimeSeries insert
                    self.redis_client.execute_command("TS.ADD", sensor_key, timestamp, f"{value:.2f}")
                except Exception:
                    # Fallback: Use sorted set (timestamp as score, value as member)
                    self.redis_client.zadd(sensor_key, {f"{value:.2f}": timestamp})
                
                data_points.append((sensor_key, timestamp, value))
            
            current_time += timedelta(seconds=interval_seconds)
            
            # Progress indicator
            if len(data_points) % (len(sensors) * 6) == 0:  # Every minute
                elapsed = (current_time - start_time).total_seconds() / 60
                print(f"📊 Generated {len(data_points)} data points ({elapsed:.1f} min elapsed)")
        
        print(f"✅ IoT simulation complete: {len(data_points)} total data points")
        
        # Query and analyze data
        self.analyze_iot_data(sensors, start_time, end_time)
        
        return data_points
    
    def analyze_iot_data(self, sensors: Dict, start_time: datetime, end_time: datetime):
        """Analyze generated IoT data"""
        print("\n📈 Analyzing IoT sensor data...")
        
        start_ts = int(start_time.timestamp() * 1000)
        end_ts = int(end_time.timestamp() * 1000)
        
        for sensor_key, config in sensors.items():
            try:
                # Try RedisTimeSeries range query
                result = self.redis_client.execute_command(
                    "TS.RANGE", sensor_key, start_ts, end_ts
                )
                
                if result:
                    values = [float(point[1]) for point in result]
                    avg_value = sum(values) / len(values)
                    min_value = min(values)
                    max_value = max(values)
                    
                    print(f"📊 {sensor_key}:")
                    print(f"   📈 Data points: {len(values)}")
                    print(f"   📊 Average: {avg_value:.2f} {config['unit']}")
                    print(f"   📉 Min: {min_value:.2f} {config['unit']}")
                    print(f"   📊 Max: {max_value:.2f} {config['unit']}")
                
            except Exception as e:
                # Fallback: Query sorted set
                try:
                    result = self.redis_client.zrangebyscore(sensor_key, start_ts, end_ts, withscores=True)
                    if result:
                        values = [float(item[0]) for item in result]
                        avg_value = sum(values) / len(values)
                        print(f"📊 {sensor_key}: {len(values)} points, avg: {avg_value:.2f} {config['unit']}")
                except Exception as e2:
                    print(f"❌ Error analyzing {sensor_key}: {e2}")
    
    # ===============================================
    # Test Scenario 2: Application Metrics
    # ===============================================
    
    def test_application_metrics(self, duration_minutes: int = 3):
        """Test application performance metrics"""
        print("\n📊 Test Scenario 2: Application Metrics")
        print("=" * 50)
        
        metrics = {
            "ts:cpu:server1": {"min": 10.0, "max": 95.0, "unit": "%"},
            "ts:memory:server1": {"min": 2048, "max": 8192, "unit": "MB"},
            "ts:cpu:server2": {"min": 5.0, "max": 90.0, "unit": "%"},
            "ts:memory:server2": {"min": 1024, "max": 6144, "unit": "MB"},
        }
        
        # Create retention policies and aggregations
        for metric_key, config in metrics.items():
            try:
                # Create with retention policy (1 week)
                self.redis_client.execute_command(
                    "TS.CREATE", metric_key,
                    "RETENTION", 604800000,  # 1 week in milliseconds
                    "LABELS", "type", "metric", "unit", config["unit"]
                )
                
                # Create aggregated views (hourly averages)
                agg_key = f"{metric_key}:hourly"
                self.redis_client.execute_command(
                    "TS.CREATE", agg_key,
                    "LABELS", "type", "aggregation", "resolution", "hourly"
                )
                
                # Create aggregation rule
                self.redis_client.execute_command(
                    "TS.CREATERULE", metric_key, agg_key, "AGGREGATION", "AVG", 3600000  # 1 hour
                )
                
                print(f"✅ Created metric with aggregation: {metric_key}")
                
            except Exception as e:
                print(f"⚠️  Using basic time series for {metric_key}: {e}")
        
        # Generate realistic application metrics
        start_time = datetime.now()
        current_time = start_time
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        data_count = 0
        while current_time < end_time:
            timestamp = int(current_time.timestamp() * 1000)
            
            for metric_key, config in metrics.items():
                # Generate realistic patterns
                if "cpu" in metric_key:
                    # CPU usage with spikes
                    base_cpu = 20 + 30 * np.sin(2 * np.pi * current_time.minute / 60)
                    spike = random.choice([0, 0, 0, 40]) if random.random() < 0.1 else 0  # 10% chance of spike
                    value = max(config["min"], min(config["max"], base_cpu + spike))
                    
                elif "memory" in metric_key:
                    # Memory usage gradually increasing with occasional GC drops
                    base_memory = config["min"] + (config["max"] - config["min"]) * 0.6
                    trend = (current_time - start_time).total_seconds() / 60 * 50  # Gradual increase
                    gc_drop = -500 if random.random() < 0.05 else 0  # 5% chance of GC
                    value = max(config["min"], min(config["max"], base_memory + trend + gc_drop))
                
                try:
                    self.redis_client.execute_command("TS.ADD", metric_key, timestamp, f"{value:.2f}")
                    data_count += 1
                except Exception:
                    # Fallback
                    self.redis_client.zadd(metric_key, {f"{value:.2f}": timestamp})
                    data_count += 1
            
            current_time += timedelta(seconds=5)  # Every 5 seconds
        
        print(f"✅ Application metrics simulation complete: {data_count} data points")
        
        # Analyze metrics
        self.analyze_application_metrics(metrics)
    
    def analyze_application_metrics(self, metrics: Dict):
        """Analyze application metrics with aggregations"""
        print("\n📈 Analyzing application metrics...")
        
        for metric_key, config in metrics.items():
            try:
                # Get latest values
                latest = self.redis_client.execute_command("TS.GET", metric_key)
                if latest:
                    timestamp, value = latest
                    dt = datetime.fromtimestamp(timestamp / 1000)
                    print(f"🔧 {metric_key}: {value} {config['unit']} (latest: {dt.strftime('%H:%M:%S')})")
                
                # Check if aggregated data exists
                agg_key = f"{metric_key}:hourly"
                try:
                    agg_info = self.redis_client.execute_command("TS.INFO", agg_key)
                    print(f"📊 Hourly aggregation available for {metric_key}")
                except:
                    pass
                    
            except Exception as e:
                print(f"⚠️  Error analyzing {metric_key}: {e}")
    
    # ===============================================
    # Test Scenario 3: Financial Time Series
    # ===============================================
    
    def get_real_stock_data(self, symbol: str, days: int = 30) -> Optional[List[Dict]]:
        """Fetch real stock data from Alpha Vantage API (free tier)"""
        
        # Try Alpha Vantage first (requires API key)
        api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
        if api_key:
            try:
                url = f"https://www.alphavantage.co/query"
                params = {
                    "function": "TIME_SERIES_DAILY",
                    "symbol": symbol,
                    "apikey": api_key,
                    "outputsize": "compact"  # Last 100 days
                }
                
                response = requests.get(url, params=params, timeout=10)
                data = response.json()
                
                if "Time Series (Daily)" in data:
                    time_series = data["Time Series (Daily)"]
                    stock_data = []
                    
                    # Sort by date and take last N days
                    sorted_dates = sorted(time_series.keys(), reverse=True)[:days]
                    
                    for date_str in reversed(sorted_dates):  # Chronological order
                        daily_data = time_series[date_str]
                        stock_data.append({
                            "date": date_str,
                            "open": float(daily_data["1. open"]),
                            "high": float(daily_data["2. high"]),
                            "low": float(daily_data["3. low"]),
                            "close": float(daily_data["4. close"]),
                            "volume": int(daily_data["5. volume"])
                        })
                    
                    print(f"✅ Fetched {len(stock_data)} days of real data for {symbol}")
                    return stock_data
                    
                elif "Note" in data:
                    print(f"⚠️  API rate limit for {symbol}: {data['Note']}")
                elif "Error Message" in data:
                    print(f"❌ API error for {symbol}: {data['Error Message']}")
                    
            except Exception as e:
                print(f"⚠️  Error fetching real data for {symbol}: {e}")
        
        # Fallback: Use realistic simulated data based on actual market patterns
        return self.generate_realistic_stock_data(symbol, days)
    
    def generate_realistic_stock_data(self, symbol: str, days: int) -> List[Dict]:
        """Generate realistic stock data based on actual market patterns"""
        
        # Real approximate price ranges (as of 2024)
        base_prices = {
            "AAPL": 175.0, "MSFT": 420.0, "GOOGL": 140.0, 
            "AMZN": 155.0, "TSLA": 250.0, "NVDA": 870.0,
            "META": 485.0, "NFLX": 450.0, "ORCL": 115.0, "CRM": 280.0
        }
        
        # Market volatility patterns
        volatilities = {
            "AAPL": 0.02, "MSFT": 0.025, "GOOGL": 0.03,
            "AMZN": 0.035, "TSLA": 0.06, "NVDA": 0.045,
            "META": 0.04, "NFLX": 0.05, "ORCL": 0.02, "CRM": 0.03
        }
        
        base_price = base_prices.get(symbol, 100.0)
        volatility = volatilities.get(symbol, 0.03)
        
        stock_data = []
        current_price = base_price
        
        for i in range(days):
            date = (datetime.now() - timedelta(days=days-1-i)).strftime('%Y-%m-%d')
            
            # Generate realistic daily movement
            daily_return = np.random.normal(0.001, volatility)  # Slight upward bias
            
            # Add market regime effects
            if i % 20 == 0:  # Every 20 days, simulate news impact
                daily_return += np.random.normal(0, volatility * 2)
            
            # Calculate OHLC
            open_price = current_price
            close_price = open_price * (1 + daily_return)
            
            # Intraday volatility
            intraday_range = open_price * volatility * np.random.uniform(0.5, 1.5)
            high_price = max(open_price, close_price) + intraday_range * np.random.uniform(0, 0.7)
            low_price = min(open_price, close_price) - intraday_range * np.random.uniform(0, 0.7)
            
            # Realistic volume (varies by stock)
            base_volume = {"AAPL": 50000000, "MSFT": 30000000, "TSLA": 80000000}.get(symbol, 20000000)
            volume = int(base_volume * np.random.uniform(0.5, 2.0))
            
            stock_data.append({
                "date": date,
                "open": round(open_price, 2),
                "high": round(high_price, 2),
                "low": round(low_price, 2),
                "close": round(close_price, 2),
                "volume": volume
            })
            
            current_price = close_price
        
        return stock_data
    
    def test_financial_time_series(self, use_real_data: bool = True):
        """Test financial data patterns with real stock data"""
        print("\n💰 Test Scenario 3: Real Financial Time Series")
        print("=" * 50)
        
        # Popular stocks for testing
        stocks = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA"]
        
        if use_real_data:
            print("📊 Fetching real stock market data...")
            api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
            if not api_key:
                print("💡 For real data, add ALPHA_VANTAGE_API_KEY to .env file")
                print("   Get free API key at: https://www.alphavantage.co/support/#api-key")
                print("🔄 Using realistic simulated data instead...")
        
        stock_data_cache = {}
        
        # Create time series for different price types
        for stock in stocks:
            for price_type in ["close", "high", "low", "volume"]:
                key = f"ts:stock:{stock}:{price_type}"
                try:
                    labels = ["type", "stock", "symbol", stock, "price_type", price_type]
                    if price_type == "volume":
                        labels.extend(["unit", "shares"])
                    else:
                        labels.extend(["unit", "USD"])
                    
                    self.redis_client.execute_command(
                        "TS.CREATE", key,
                        "RETENTION", 31536000000,  # 1 year retention
                        "LABELS", *labels
                    )
                    
                except Exception as e:
                    print(f"⚠️  Using fallback for {stock}:{price_type}: {e}")
            
            print(f"📈 Created time series for {stock} (close, high, low, volume)")
        
        # Fetch and store real stock data
        total_data_points = 0
        
        for stock in stocks:
            print(f"\n📊 Processing {stock}...")
            
            # Get real or simulated data
            if use_real_data:
                stock_data = self.get_real_stock_data(stock, days=30)
            else:
                stock_data = self.generate_realistic_stock_data(stock, days=30)
            
            if not stock_data:
                print(f"❌ No data available for {stock}")
                continue
            
            stock_data_cache[stock] = stock_data
            
            # Store data in Redis time series
            for day_data in stock_data:
                # Parse date to timestamp
                date_obj = datetime.strptime(day_data["date"], '%Y-%m-%d')
                timestamp = int(date_obj.timestamp() * 1000)
                
                # Store different price types
                price_data = {
                    "close": day_data["close"],
                    "high": day_data["high"], 
                    "low": day_data["low"],
                    "volume": day_data["volume"]
                }
                
                for price_type, value in price_data.items():
                    key = f"ts:stock:{stock}:{price_type}"
                    try:
                        self.redis_client.execute_command("TS.ADD", key, timestamp, str(value))
                        total_data_points += 1
                    except Exception:
                        # Fallback to sorted set
                        self.redis_client.zadd(key, {str(value): timestamp})
                        total_data_points += 1
        
        print(f"\n✅ Stored {total_data_points} real financial data points")
        
        # Perform advanced financial analysis
        self.analyze_real_stock_performance(stocks, stock_data_cache)
    
    def calculate_technical_indicators(self, prices: List[float]) -> Dict[str, float]:
        """Calculate common technical indicators"""
        if len(prices) < 20:
            return {}
        
        prices_array = np.array(prices)
        
        # Simple Moving Averages
        sma_5 = np.mean(prices_array[-5:]) if len(prices) >= 5 else prices_array[-1]
        sma_20 = np.mean(prices_array[-20:]) if len(prices) >= 20 else prices_array[-1]
        
        # Volatility (standard deviation of returns)
        returns = np.diff(prices_array) / prices_array[:-1]
        volatility = np.std(returns) * np.sqrt(252)  # Annualized
        
        # RSI (Relative Strength Index) - simplified
        if len(returns) >= 14:
            gains = np.where(returns > 0, returns, 0)
            losses = np.where(returns < 0, -returns, 0)
            avg_gain = np.mean(gains[-14:])
            avg_loss = np.mean(losses[-14:])
            rs = avg_gain / avg_loss if avg_loss != 0 else 100
            rsi = 100 - (100 / (1 + rs))
        else:
            rsi = 50  # Neutral
        
        # Price momentum
        momentum = ((prices_array[-1] - prices_array[-10]) / prices_array[-10] * 100) if len(prices) >= 10 else 0
        
        return {
            "sma_5": round(sma_5, 2),
            "sma_20": round(sma_20, 2),
            "volatility": round(volatility * 100, 2),  # As percentage
            "rsi": round(rsi, 1),
            "momentum_10d": round(momentum, 2)
        }
    
    def analyze_real_stock_performance(self, stocks: List[str], stock_data_cache: Dict):
        """Comprehensive analysis of real stock performance"""
        print("\n📊 Advanced Stock Performance Analysis")
        print("=" * 50)
        
        analysis_results = {}
        
        for stock in stocks:
            if stock not in stock_data_cache or not stock_data_cache[stock]:
                continue
                
            stock_data = stock_data_cache[stock]
            
            # Extract price data
            close_prices = [day["close"] for day in stock_data]
            high_prices = [day["high"] for day in stock_data]
            low_prices = [day["low"] for day in stock_data]
            volumes = [day["volume"] for day in stock_data]
            
            if len(close_prices) < 2:
                continue
            
            # Basic performance metrics
            first_price = close_prices[0]
            last_price = close_prices[-1]
            total_return = ((last_price - first_price) / first_price) * 100
            
            # Price statistics
            max_price = max(high_prices)
            min_price = min(low_prices)
            avg_price = np.mean(close_prices)
            price_range = ((max_price - min_price) / avg_price) * 100
            
            # Volume analysis
            avg_volume = np.mean(volumes)
            volume_trend = ((volumes[-1] - np.mean(volumes[:5])) / np.mean(volumes[:5])) * 100 if len(volumes) >= 5 else 0
            
            # Technical indicators
            indicators = self.calculate_technical_indicators(close_prices)
            
            # Trading signals
            signals = []
            if indicators.get("rsi", 0) < 30:
                signals.append("Oversold (RSI < 30)")
            elif indicators.get("rsi", 0) > 70:
                signals.append("Overbought (RSI > 70)")
            
            if indicators.get("sma_5", 0) > indicators.get("sma_20", 0):
                signals.append("Bullish (SMA5 > SMA20)")
            elif indicators.get("sma_5", 0) < indicators.get("sma_20", 0):
                signals.append("Bearish (SMA5 < SMA20)")
            
            # Store results
            analysis_results[stock] = {
                "total_return": total_return,
                "current_price": last_price,
                "max_price": max_price,
                "min_price": min_price,
                "price_range": price_range,
                "avg_volume": avg_volume,
                "volume_trend": volume_trend,
                "indicators": indicators,
                "signals": signals
            }
        
        # Display comprehensive analysis
        print("\n📈 Stock Performance Summary:")
        print("-" * 80)
        print(f"{'Stock':<8} {'Price':<10} {'Return':<10} {'Vol%':<8} {'RSI':<6} {'Signals':<20}")
        print("-" * 80)
        
        for stock, analysis in analysis_results.items():
            return_str = f"{analysis['total_return']:+.1f}%"
            vol_str = f"{analysis['indicators'].get('volatility', 0):.1f}%"
            rsi_str = f"{analysis['indicators'].get('rsi', 0):.0f}"
            signals_str = ", ".join(analysis['signals'][:2])  # First 2 signals
            
            print(f"{stock:<8} ${analysis['current_price']:<9.2f} {return_str:<10} {vol_str:<8} {rsi_str:<6} {signals_str:<20}")
        
        # Market analysis
        if analysis_results:
            all_returns = [analysis['total_return'] for analysis in analysis_results.values()]
            market_return = np.mean(all_returns)
            
            print(f"\n📊 Market Overview:")
            print(f"   Average Return: {market_return:+.1f}%")
            print(f"   Best Performer: {max(analysis_results.keys(), key=lambda x: analysis_results[x]['total_return'])}: {max(all_returns):+.1f}%")
            print(f"   Worst Performer: {min(analysis_results.keys(), key=lambda x: analysis_results[x]['total_return'])}: {min(all_returns):+.1f}%")
            
            # Risk analysis
            volatilities = [analysis['indicators'].get('volatility', 0) for analysis in analysis_results.values()]
            avg_volatility = np.mean(volatilities)
            print(f"   Average Volatility: {avg_volatility:.1f}%")
            
            # Portfolio suggestions
            print(f"\n💡 Portfolio Insights:")
            
            # Low volatility stocks
            low_vol_stocks = [stock for stock, analysis in analysis_results.items() 
                            if analysis['indicators'].get('volatility', 0) < avg_volatility]
            if low_vol_stocks:
                print(f"   🛡️  Lower Risk: {', '.join(low_vol_stocks)}")
            
            # High momentum stocks  
            high_momentum = [stock for stock, analysis in analysis_results.items()
                           if analysis['indicators'].get('momentum_10d', 0) > 2]
            if high_momentum:
                print(f"   🚀 High Momentum: {', '.join(high_momentum)}")
            
            # Value opportunities
            oversold = [stock for stock, analysis in analysis_results.items()
                       if analysis['indicators'].get('rsi', 50) < 35]
            if oversold:
                print(f"   💎 Potential Value: {', '.join(oversold)} (Oversold)")
        
        # Store analysis in Redis for future reference
        try:
            analysis_key = "financial_analysis:summary"
            analysis_json = json.dumps(analysis_results, indent=2)
            self.redis_client.set(analysis_key, analysis_json, ex=86400)  # 24 hour expiry
            print(f"\n💾 Analysis cached in Redis: {analysis_key}")
        except Exception as e:
            print(f"⚠️  Could not cache analysis: {e}")
        
        return analysis_results
    
    # ===============================================
    # Test Scenario 4: Weather Data
    # ===============================================
    
    def test_weather_data(self):
        """Test weather monitoring data"""
        print("\n🌤️  Test Scenario 4: Weather Monitoring")
        print("=" * 50)
        
        cities = ["Seattle", "NewYork", "LosAngeles", "Chicago", "Miami"]
        weather_metrics = ["temperature", "humidity", "pressure", "windspeed"]
        
        # Create weather time series
        for city in cities:
            for metric in weather_metrics:
                key = f"ts:weather:{city}:{metric}"
                try:
                    self.redis_client.execute_command(
                        "TS.CREATE", key,
                        "LABELS", "city", city, "metric", metric
                    )
                except Exception:
                    pass  # Use fallback
        
        # Generate hourly weather data for past week
        for hour in range(168):  # 24 * 7 = 168 hours
            timestamp = int((datetime.now() - timedelta(hours=168-hour)).timestamp() * 1000)
            
            for city in cities:
                # City-specific weather patterns
                if city == "Seattle":
                    temp_base, humidity_base = 15, 70
                elif city == "Miami":
                    temp_base, humidity_base = 28, 80
                elif city == "Chicago":
                    temp_base, humidity_base = 10, 60
                elif city == "NewYork":
                    temp_base, humidity_base = 18, 65
                else:  # LosAngeles
                    temp_base, humidity_base = 25, 50
                
                # Generate weather values
                hour_of_day = hour % 24
                temp_variation = 5 * np.sin(2 * np.pi * hour_of_day / 24)  # Daily cycle
                
                weather_data = {
                    "temperature": temp_base + temp_variation + random.uniform(-2, 2),
                    "humidity": humidity_base + random.uniform(-10, 10),
                    "pressure": 1013 + random.uniform(-20, 20),
                    "windspeed": abs(random.uniform(0, 15))
                }
                
                for metric, value in weather_data.items():
                    key = f"ts:weather:{city}:{metric}"
                    try:
                        self.redis_client.execute_command("TS.ADD", key, timestamp, f"{value:.1f}")
                    except Exception:
                        self.redis_client.zadd(key, {f"{value:.1f}": timestamp})
        
        print(f"✅ Generated weather data for {len(cities)} cities over 1 week")
        self.analyze_weather_data(cities, weather_metrics)
    
    def analyze_weather_data(self, cities: List[str], metrics: List[str]):
        """Analyze weather patterns"""
        print("\n🌡️  Weather analysis...")
        
        for city in cities:
            print(f"\n📍 {city}:")
            for metric in metrics:
                key = f"ts:weather:{city}:{metric}"
                try:
                    # Get average for the week
                    result = self.redis_client.execute_command("TS.RANGE", key, "-", "+")
                    if result:
                        values = [float(point[1]) for point in result]
                        avg_value = sum(values) / len(values)
                        unit = {"temperature": "°C", "humidity": "%", "pressure": "hPa", "windspeed": "km/h"}[metric]
                        print(f"   {metric}: {avg_value:.1f} {unit} (avg)")
                except Exception:
                    try:
                        result = self.redis_client.zrange(key, 0, -1)
                        if result:
                            values = [float(val) for val in result]
                            avg_value = sum(values) / len(values)
                            print(f"   {metric}: {avg_value:.1f} (avg)")
                    except:
                        pass
    
    # ===============================================
    # Performance Testing
    # ===============================================
    
    def test_performance(self, num_series: int = 10, points_per_series: int = 1000):
        """Test time series performance"""
        print(f"\n⚡ Performance Test: {num_series} series × {points_per_series} points")
        print("=" * 60)
        
        # Create multiple time series
        series_keys = []
        for i in range(num_series):
            key = f"ts:perf:series_{i}"
            series_keys.append(key)
            try:
                self.redis_client.execute_command("TS.CREATE", key)
            except Exception:
                pass  # Will use fallback
        
        # Test write performance
        print("📝 Testing write performance...")
        start_time = time.time()
        
        for series_idx, key in enumerate(series_keys):
            base_timestamp = int(datetime.now().timestamp() * 1000)
            
            for point_idx in range(points_per_series):
                timestamp = base_timestamp + (point_idx * 1000)  # 1 second intervals
                value = 100 + 50 * np.sin(2 * np.pi * point_idx / 100) + random.uniform(-5, 5)
                
                try:
                    self.redis_client.execute_command("TS.ADD", key, timestamp, f"{value:.2f}")
                except Exception:
                    # Fallback to sorted set
                    self.redis_client.zadd(key, {f"{value:.2f}": timestamp})
        
        write_time = time.time() - start_time
        total_points = num_series * points_per_series
        write_rate = total_points / write_time
        
        print(f"✅ Write performance: {total_points:,} points in {write_time:.2f}s")
        print(f"📊 Write rate: {write_rate:,.0f} points/second")
        
        # Test read performance
        print("\n📖 Testing read performance...")
        start_time = time.time()
        
        total_read_points = 0
        for key in series_keys:
            try:
                result = self.redis_client.execute_command("TS.RANGE", key, "-", "+")
                if result:
                    total_read_points += len(result)
            except Exception:
                # Fallback
                result = self.redis_client.zrange(key, 0, -1)
                if result:
                    total_read_points += len(result)
        
        read_time = time.time() - start_time
        read_rate = total_read_points / read_time if read_time > 0 else 0
        
        print(f"✅ Read performance: {total_read_points:,} points in {read_time:.2f}s")
        print(f"📊 Read rate: {read_rate:,.0f} points/second")
        
        return {
            "write_rate_per_second": write_rate,
            "read_rate_per_second": read_rate,
            "total_points": total_points
        }
    
    # ===============================================
    # Main Test Runner
    # ===============================================
    
    def run_comprehensive_test(self):
        """Run all time series test scenarios"""
        print("🚀 Azure Managed Redis - Time Series Comprehensive Test")
        print("=" * 60)
        print(f"📍 Testing against: {self.redis_host}:{self.redis_port}")
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Clean up before starting
        self.cleanup_test_data()
        
        test_results = {}
        
        try:
            # Test 1: IoT Sensor Data
            test_results["iot_data"] = self.test_iot_sensor_data(duration_minutes=2)
            
            # Test 2: Application Metrics
            test_results["app_metrics"] = self.test_application_metrics(duration_minutes=1)
            
            # Test 3: Financial Data (with real market data)
            test_results["financial_data"] = self.test_financial_time_series(use_real_data=True)
            
            # Test 4: Weather Data
            test_results["weather_data"] = self.test_weather_data()
            
            # Test 5: Performance Test
            test_results["performance"] = self.test_performance(num_series=5, points_per_series=500)
            
            # Summary
            print(f"\n🎉 All tests completed successfully!")
            print("=" * 60)
            print("📊 Test Summary:")
            
            if "iot_data" in test_results:
                print(f"   🌡️  IoT Sensors: {len(test_results['iot_data'])} data points")
            
            if "performance" in test_results:
                perf = test_results["performance"]
                print(f"   ⚡ Performance: {perf['write_rate_per_second']:,.0f} writes/sec, {perf['read_rate_per_second']:,.0f} reads/sec")
            
            print(f"🕐 Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
            raise
        
        return test_results

def main():
    """Main execution function"""
    try:
        # Initialize test suite
        test_suite = AMRTimeSeriesTest()
        
        # Run comprehensive tests
        results = test_suite.run_comprehensive_test()
        
        print(f"\n✅ Time series testing completed successfully!")
        
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        raise

if __name__ == "__main__":
    main()