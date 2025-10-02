import os
import redis
import time
import random
import numpy as np
from datetime import datetime, timedelta
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

class RedisTimeSeriesDemo:
    """
    Focused demo of RedisTimeSeries features in Azure Managed Redis
    Demonstrates native RedisTimeSeries commands and capabilities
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
        
        print(f"🔌 Connected to Azure Managed Redis: {self.redis_host}:{self.redis_port}")
        self.verify_timeseries_support()
    
    def verify_timeseries_support(self):
        """Verify RedisTimeSeries module is available"""
        try:
            modules = self.redis_client.execute_command("MODULE", "LIST")
            timeseries_available = any("timeseries" in str(module).lower() for module in modules)
            
            if timeseries_available:
                print("✅ RedisTimeSeries module is available")
                
                # Get module info
                try:
                    info = self.redis_client.execute_command("TS.INFO", "nonexistent")
                except Exception as e:
                    if "not exist" in str(e):
                        print("✅ RedisTimeSeries commands are working")
            else:
                print("❌ RedisTimeSeries module not found!")
                print("Available modules:", modules)
                raise Exception("RedisTimeSeries module is required for this demo")
                
        except Exception as e:
            print(f"❌ Error checking RedisTimeSeries: {e}")
            raise
    
    def demo_basic_operations(self):
        """Demonstrate basic RedisTimeSeries operations"""
        print("\n📊 Demo 1: Basic RedisTimeSeries Operations")
        print("=" * 50)
        
        # Create a time series
        ts_key = "demo:temperature:sensor1"
        
        try:
            # Delete if exists
            self.redis_client.delete(ts_key)
            
            # Create time series with metadata
            result = self.redis_client.execute_command(
                "TS.CREATE", ts_key,
                "RETENTION", 86400000,  # 24 hours in milliseconds
                "LABELS", "sensor", "temp1", "location", "office", "unit", "celsius"
            )
            print(f"✅ Created time series: {ts_key}")
            
            # Add some data points
            current_time = int(datetime.now().timestamp() * 1000)
            temperatures = [20.1, 20.5, 21.2, 20.8, 19.9, 21.5, 22.0]
            
            for i, temp in enumerate(temperatures):
                timestamp = current_time + (i * 60000)  # 1 minute intervals
                self.redis_client.execute_command("TS.ADD", ts_key, timestamp, temp)
                print(f"📊 Added: {temp}°C at {datetime.fromtimestamp(timestamp/1000).strftime('%H:%M:%S')}")
            
            # Query the data
            print("\n📈 Querying time series data:")
            result = self.redis_client.execute_command("TS.RANGE", ts_key, "-", "+")
            
            for timestamp, value in result:
                dt = datetime.fromtimestamp(timestamp / 1000)
                print(f"   {dt.strftime('%H:%M:%S')}: {value}°C")
            
            # Get time series info
            print("\n📋 Time series information:")
            info = self.redis_client.execute_command("TS.INFO", ts_key)
            
            # Parse info response (it's a list of key-value pairs)
            info_dict = {}
            for i in range(0, len(info), 2):
                key = info[i].decode() if isinstance(info[i], bytes) else str(info[i])
                value = info[i+1]
                info_dict[key] = value
            
            print(f"   Total samples: {info_dict.get('totalSamples', 'N/A')}")
            print(f"   Memory usage: {info_dict.get('memoryUsage', 'N/A')} bytes")
            print(f"   Retention: {info_dict.get('retentionTime', 'N/A')} ms")
            
        except Exception as e:
            print(f"❌ Error in basic operations: {e}")
    
    def demo_aggregations(self):
        """Demonstrate RedisTimeSeries aggregations"""
        print("\n📊 Demo 2: RedisTimeSeries Aggregations")
        print("=" * 50)
        
        # Create source time series
        source_key = "demo:cpu:usage"
        hourly_avg_key = "demo:cpu:usage:hourly_avg"
        
        try:
            # Clean up
            self.redis_client.delete(source_key, hourly_avg_key)
            
            # Create source time series
            self.redis_client.execute_command(
                "TS.CREATE", source_key,
                "LABELS", "metric", "cpu", "server", "web01"
            )
            
            # Create aggregation time series
            self.redis_client.execute_command(
                "TS.CREATE", hourly_avg_key,
                "LABELS", "metric", "cpu", "server", "web01", "aggregation", "hourly_avg"
            )
            
            # Create aggregation rule (average every hour)
            self.redis_client.execute_command(
                "TS.CREATERULE", source_key, hourly_avg_key,
                "AGGREGATION", "AVG", 3600000  # 1 hour in milliseconds
            )
            
            print("✅ Created aggregation rule: hourly average CPU usage")
            
            # Generate sample data over several hours
            start_time = int((datetime.now() - timedelta(hours=3)).timestamp() * 1000)
            
            for hour in range(3):
                hour_start = start_time + (hour * 3600000)  # 1 hour intervals
                
                # Generate 60 data points for this hour (1 per minute)
                for minute in range(60):
                    timestamp = hour_start + (minute * 60000)
                    
                    # Simulate CPU usage pattern
                    base_cpu = 30 + 20 * np.sin(2 * np.pi * minute / 60)  # Hourly pattern
                    noise = random.uniform(-5, 5)
                    cpu_usage = max(0, min(100, base_cpu + noise))
                    
                    self.redis_client.execute_command("TS.ADD", source_key, timestamp, f"{cpu_usage:.1f}")
                
                print(f"📊 Generated hour {hour + 1}: 60 CPU usage samples")
            
            # Wait a moment for aggregation to process
            time.sleep(1)
            
            # Query aggregated data
            print("\n📈 Hourly averaged CPU usage:")
            agg_result = self.redis_client.execute_command("TS.RANGE", hourly_avg_key, "-", "+")
            
            for timestamp, avg_value in agg_result:
                dt = datetime.fromtimestamp(timestamp / 1000)
                print(f"   {dt.strftime('%Y-%m-%d %H:00')}: {float(avg_value):.1f}% avg CPU")
            
            # Compare with raw data from last hour
            print("\n📊 Raw data from last 10 minutes:")
            last_10_min = int((datetime.now() - timedelta(minutes=10)).timestamp() * 1000)
            raw_result = self.redis_client.execute_command("TS.RANGE", source_key, last_10_min, "+")
            
            if raw_result:
                for timestamp, value in raw_result[-5:]:  # Show last 5 points
                    dt = datetime.fromtimestamp(timestamp / 1000)
                    print(f"   {dt.strftime('%H:%M:%S')}: {value}%")
            
        except Exception as e:
            print(f"❌ Error in aggregations demo: {e}")
    
    def demo_multi_series_queries(self):
        """Demonstrate multi-series queries with labels"""
        print("\n📊 Demo 3: Multi-Series Queries with Labels")
        print("=" * 50)
        
        # Create multiple related time series
        servers = ["web01", "web02", "db01"]
        metrics = ["cpu", "memory", "disk"]
        
        series_created = []
        
        try:
            # Create time series for each server/metric combination
            for server in servers:
                for metric in metrics:
                    ts_key = f"demo:{metric}:{server}"
                    
                    # Delete if exists
                    self.redis_client.delete(ts_key)
                    
                    # Create with labels
                    self.redis_client.execute_command(
                        "TS.CREATE", ts_key,
                        "LABELS", "server", server, "metric", metric
                    )
                    series_created.append(ts_key)
                    
                    # Add sample data
                    current_time = int(datetime.now().timestamp() * 1000)
                    
                    for i in range(10):  # 10 data points
                        timestamp = current_time + (i * 30000)  # 30 second intervals
                        
                        # Generate realistic values based on metric type
                        if metric == "cpu":
                            base_value = {"web01": 45, "web02": 50, "db01": 70}[server]
                            value = base_value + random.uniform(-10, 10)
                        elif metric == "memory":
                            base_value = {"web01": 60, "web02": 55, "db01": 80}[server]  
                            value = base_value + random.uniform(-5, 5)
                        else:  # disk
                            base_value = {"web01": 30, "web02": 35, "db01": 60}[server]
                            value = base_value + random.uniform(-5, 5)
                        
                        value = max(0, min(100, value))  # Clamp to 0-100%
                        
                        self.redis_client.execute_command("TS.ADD", ts_key, timestamp, f"{value:.1f}")
            
            print(f"✅ Created {len(series_created)} time series")
            
            # Query by label - get all CPU metrics
            print("\n📈 CPU usage across all servers:")
            try:
                # TS.MRANGE with label filter
                result = self.redis_client.execute_command(
                    "TS.MRANGE", "-", "+",
                    "FILTER", "metric=cpu"
                )
                
                for series_data in result:
                    series_key = series_data[0]
                    labels = series_data[1]
                    samples = series_data[2]
                    
                    # Extract server name from labels
                    server_name = "unknown"
                    for i in range(0, len(labels), 2):
                        if labels[i] == "server":
                            server_name = labels[i+1]
                            break
                    
                    if samples:
                        latest_value = samples[-1][1]  # Last sample value
                        print(f"   {server_name}: {latest_value}% (latest)")
            
            except Exception as e:
                print(f"⚠️  Multi-range query not supported: {e}")
                
                # Fallback: query individual series
                print("\n📈 CPU usage (individual queries):")
                for server in servers:
                    cpu_key = f"demo:cpu:{server}"
                    try:
                        latest = self.redis_client.execute_command("TS.GET", cpu_key)
                        if latest:
                            print(f"   {server}: {latest[1]}% (latest)")
                    except Exception as e2:
                        print(f"   {server}: Error - {e2}")
            
            # Query high memory usage servers
            print(f"\n🔍 Checking for high memory usage (>70%):")
            for server in servers:
                memory_key = f"demo:memory:{server}"
                try:
                    result = self.redis_client.execute_command("TS.RANGE", memory_key, "-", "+")
                    if result:
                        # Check if any sample is >70%
                        high_usage = [sample for sample in result if float(sample[1]) > 70]
                        if high_usage:
                            avg_high = sum(float(sample[1]) for sample in high_usage) / len(high_usage)
                            print(f"   ⚠️  {server}: {len(high_usage)} samples >70%, avg: {avg_high:.1f}%")
                        else:
                            print(f"   ✅ {server}: Memory usage normal")
                except Exception as e:
                    print(f"   ❌ {server}: Error checking memory - {e}")
                    
        except Exception as e:
            print(f"❌ Error in multi-series demo: {e}")
    
    def demo_downsampling_compaction(self):
        """Demonstrate downsampling and compaction rules"""
        print("\n📊 Demo 4: Downsampling and Compaction")
        print("=" * 50)
        
        # Create high-resolution source series
        source_key = "demo:temperature:raw"
        minute_avg_key = "demo:temperature:1min_avg"
        hour_avg_key = "demo:temperature:1hour_avg"
        
        try:
            # Clean up
            self.redis_client.delete(source_key, minute_avg_key, hour_avg_key)
            
            # Create source time series (high frequency)
            self.redis_client.execute_command(
                "TS.CREATE", source_key,
                "RETENTION", 3600000,  # 1 hour retention for raw data
                "LABELS", "sensor", "outdoor", "resolution", "raw"
            )
            
            # Create minute averages
            self.redis_client.execute_command(
                "TS.CREATE", minute_avg_key,
                "RETENTION", 86400000,  # 24 hours retention
                "LABELS", "sensor", "outdoor", "resolution", "1min"
            )
            
            # Create hourly averages  
            self.redis_client.execute_command(
                "TS.CREATE", hour_avg_key,
                "RETENTION", 2592000000,  # 30 days retention
                "LABELS", "sensor", "outdoor", "resolution", "1hour"
            )
            
            # Create compaction rules
            # Raw data -> 1 minute averages
            self.redis_client.execute_command(
                "TS.CREATERULE", source_key, minute_avg_key,
                "AGGREGATION", "AVG", 60000  # 1 minute
            )
            
            # 1 minute -> 1 hour averages
            self.redis_client.execute_command(
                "TS.CREATERULE", minute_avg_key, hour_avg_key,
                "AGGREGATION", "AVG", 3600000  # 1 hour
            )
            
            print("✅ Created downsampling pipeline: raw → 1min avg → 1hour avg")
            
            # Generate high-frequency data (every 10 seconds for 10 minutes)
            start_time = int((datetime.now() - timedelta(minutes=10)).timestamp() * 1000)
            
            print("📊 Generating high-frequency temperature data...")
            for i in range(60):  # 60 samples over 10 minutes
                timestamp = start_time + (i * 10000)  # 10 second intervals
                
                # Simulate outdoor temperature with natural variation
                base_temp = 22.0
                daily_cycle = 3 * np.sin(2 * np.pi * i / 60)  # Simulate daily temperature cycle
                noise = random.uniform(-0.5, 0.5)
                temperature = base_temp + daily_cycle + noise
                
                self.redis_client.execute_command("TS.ADD", source_key, timestamp, f"{temperature:.2f}")
            
            print("✅ Added 60 temperature samples (10-second intervals)")
            
            # Wait for aggregations to process
            time.sleep(2)
            
            # Show results at different resolutions
            print("\n📈 Data at different resolutions:")
            
            # Raw data (last 5 points)
            print("🔬 Raw data (last 5 samples):")
            raw_data = self.redis_client.execute_command("TS.RANGE", source_key, "-", "+")
            for timestamp, value in raw_data[-5:]:
                dt = datetime.fromtimestamp(timestamp / 1000)
                print(f"   {dt.strftime('%H:%M:%S')}: {value}°C")
            
            # 1-minute averages
            print("\n📊 1-minute averages:")
            minute_data = self.redis_client.execute_command("TS.RANGE", minute_avg_key, "-", "+")
            for timestamp, value in minute_data:
                dt = datetime.fromtimestamp(timestamp / 1000)
                print(f"   {dt.strftime('%H:%M')}: {float(value):.2f}°C (1min avg)")
            
            # Check storage efficiency
            print("\n💾 Storage efficiency:")
            for key, description in [(source_key, "Raw data"), (minute_avg_key, "1min avg"), (hour_avg_key, "1hour avg")]:
                try:
                    info = self.redis_client.execute_command("TS.INFO", key)
                    info_dict = {}
                    for i in range(0, len(info), 2):
                        info_dict[str(info[i])] = info[i+1]
                    
                    samples = info_dict.get('totalSamples', 0)
                    memory = info_dict.get('memoryUsage', 0)
                    print(f"   {description}: {samples} samples, {memory} bytes")
                except Exception as e:
                    print(f"   {description}: Error getting info - {e}")
                    
        except Exception as e:
            print(f"❌ Error in downsampling demo: {e}")
    
    def run_demo(self):
        """Run all RedisTimeSeries demos"""
        print("🚀 Azure Managed Redis - RedisTimeSeries Demo")
        print("=" * 60)
        print(f"📍 Server: {self.redis_host}:{self.redis_port}")
        print(f"🕐 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        try:
            # Run all demos
            self.demo_basic_operations()
            self.demo_aggregations()
            self.demo_multi_series_queries()
            self.demo_downsampling_compaction()
            
            print(f"\n🎉 All RedisTimeSeries demos completed successfully!")
            
        except Exception as e:
            print(f"❌ Demo failed: {e}")
            raise

def main():
    """Main execution function"""
    try:
        demo = RedisTimeSeriesDemo()
        demo.run_demo()
        
    except Exception as e:
        print(f"❌ Demo execution failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()