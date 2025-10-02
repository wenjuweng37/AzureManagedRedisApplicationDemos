# Azure Managed Redis POCs

A comprehensive collection of Redis proof-of-concept implementations demonstrating real-world enterprise scenarios with Azure Managed Redis.

## 📁 Project Structure

### Core Redis Examples
- **`redis-simple-test.py`** - Basic Redis connectivity and operations testing
- **`redis-with-sql.py`** - Redis as SQL database cache layer
- **`redis-ecomm-catalog-shoppingcart.py`** - E-commerce catalog and shopping cart implementation
- **`examine-redis-cached-data.py`** - Advanced Redis cache analysis and exploration tool

### LLM & AI Integration  
- **`redis-LLM-exactcaching.py`** - Interactive exact match LLM response caching
- **`redis-LLM-semantic-caching-cosine.py`** - Semantic similarity caching with cosine distance
- **`rediSearch-Index-vector-search.py`** - Vector similarity search using RediSearch module
- **`test-gpt5.py`** - GPT model integration testing

### Messaging & Communication
- **`redis-Publisher.py`** / **`redis-Subscriber.py`** - Pub/Sub messaging pattern
- **`redis-counter-ratelimiting.py`** - Rate limiting and counter implementations

### Time Series & Analytics
- **`stock_timeseries_analyzer.py`** - Real-time stock market analysis with TimeSeries module
- **`redis-timeseries-demo.py`** - RedisTimeSeries capabilities demonstration
- **`run_timeseries_tests.py`** - Comprehensive time series testing suite

### Location & Gaming Services
- **`redis-geospatial-services.py`** - Location-based services with geospatial commands
- **`redis-leaderboard-gaming.py`** - Gaming leaderboards and ranking systems


## 🚀 Quick Start

### 1. Prerequisites

**Download ODBC driver for SQL:**
(https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server?view=sql-server-ver17)


**Azure Resources Required:**
- Azure Managed Redis instance with modules: RedisTimeSeries, RediSearch, RedisBloom
- Azure SQL Database (for SQL integration scenarios)
- Azure OpenAI service (for LLM caching scenarios)

**Install Dependencies:**
```bash
pip install -r requirements.txt
```

### 2. Environment Configuration

Create `.env` file:
```env
# Azure Managed Redis
AZURE_REDIS_HOST=your-redis-instance.redis.cache.windows.net
AZURE_REDIS_PORT=10000

# Azure SQL Database  
sql_server=your-server.database.windows.net
sql_db=your-database-name

# Azure OpenAI  
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_ENDPOINT=https://your-instance.openai.azure.com/
deployment=your-chat-model
embedding_deployment=your-embedding-model

# Stock APIs  
ALPHA_VANTAGE_API_KEY=your-key
```

### 3. Authentication Setup
```bash
# Azure CLI authentication
az login

# Test connections
python redis-simple-test.py
python test-pyodbc.py
```

## 💡 Key Use Cases Demonstrated

### 🔄 **Caching Strategies**
- **SQL Result Caching**: Accelerate database queries with Redis cache layer
- **LLM Response Caching**: Reduce AI costs with intelligent response caching
- **Semantic Caching**: Match similar queries using vector embeddings

### 🧠 **AI & Machine Learning**
- **Vector Similarity Search**: Store and query embeddings for semantic matching
- **LLM Integration**: OpenAI integration with cost optimization
- **Embedding Storage**: Efficient binary data handling for ML models

### 📊 **Real-Time Analytics**
- **Time Series Data**: Stock market analysis with technical indicators
- **Financial Metrics**: OHLC data, moving averages, volatility analysis
- **Performance Monitoring**: System metrics and monitoring dashboards

### 🌍 **Location Services**
- **Geospatial Queries**: Nearby location search and distance calculations
- **Delivery Coverage**: Logistics optimization and route planning
- **Location Intelligence**: Personalized recommendations based on geography

### 🎮 **Gaming & Social**
- **Leaderboards**: Real-time rankings across multiple game types
- **Player Analytics**: Statistics tracking and skill-based matchmaking
- **Tournament Systems**: Bracket management and live scoring

### 🔔 **Messaging & Events**
- **Pub/Sub Patterns**: Real-time notifications and event streaming
- **Rate Limiting**: API throttling and access control
- **Event-Driven Architecture**: Microservices communication

## 🛠️ Interactive Tools

### Enhanced Cache Explorer
```bash
python examine-redis-cached-data.py
```
**Features:** Key analysis, pattern recognition, binary data decoding, vector embedding inspection

### Stock Market Analyzer
```bash
python stock_timeseries_analyzer.py --demo
python stock_timeseries_analyzer.py AAPL --interactive
```
**Features:** Real market data, technical indicators, performance analytics

### Vector Search Demo
```bash
python rediSearch-Index-vector-search.py
```
**Features:** Semantic similarity search, TTL management, cache optimization

## 📈 Azure Managed Redis Advantages

| Feature | Azure Managed Redis | Azure Cache for Redis |
|---------|-------------------|---------------------|
| **Modules** | RedisTimeSeries, RediSearch, RedisBloom | Limited support |
| **Performance** | 15x higher throughput | Standard performance |
| **Connections** | Up to 15,000 per instance | Up to 1,000 per instance |
| **Authentication** | Entra ID + Managed Identity | Access keys + limited AAD |
| **AI Workloads** | Native vector search support | Manual implementation required |
| **Cost** | Lower per connection | Higher operational costs |

## 🔧 Common Commands Reference

### Basic Operations
```bash
# Test connectivity
python redis-simple-test.py

# Explore cached data  
python examine-redis-cached-data.py

# SQL + Redis integration
python redis-with-sql.py
```

### Advanced Scenarios
```bash
# LLM semantic caching
python redis-LLM-semantic-caching-cosine.py

# Geospatial services
python redis-geospatial-services.py

# Gaming leaderboards
python redis-leaderboard-gaming.py

# Stock market analysis
python stock_timeseries_analyzer.py --demo
```

### Messaging Patterns
```bash
# Terminal 1: Start subscriber
python redis-Subscriber.py

# Terminal 2: Send messages
python redis-Publisher.py
```

## 🔍 Troubleshooting

**Connection Issues:**
- Verify Redis host/port in `.env`
- Check firewall rules and network connectivity
- Ensure `az login` authentication

**Module Errors:**
- Confirm RedisTimeSeries and RediSearch modules are enabled
- Use Azure portal to verify module availability

**Performance Issues:**
- Monitor connection counts and memory usage
- Use `examine-redis-cached-data.py` for cache analysis
- Consider data structure optimization

## 📚 Additional Resources

- **Migration Guide**: `Migration/MIGRATION_GUIDE.md` - Complete migration from Azure Cache for Redis
- **Data Types Guide**: `Migration/REDIS_DATA_TYPES_SUPPORT.md` - Redis data structures reference
- **Architecture Guide**: `Migration/AZURE_OPENAI_AMR_PRIVATE_NETWORK_ARCHITECTURE.md` - Private networking setup

---

*This repository demonstrates production-ready Redis patterns for enterprise applications, showcasing the power of Azure Managed Redis for modern cloud architectures.*