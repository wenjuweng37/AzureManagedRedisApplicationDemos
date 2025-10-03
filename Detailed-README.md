# Azure Managed Redis POCs

This repository contains various Redis proof-of-concept implementations and examples.

## Files Overview

### Core Redis Examples
- `examine-redis-cached-data.py` - **Enhanced Redis Cache Analysis Tool** - Comprehensive data examination with key counting, type grouping, embedding decoding, and interactive explorer
- `redis-simple-test.py` - Basic Redis testing utilities
- `redis-ecomm-catalog-shoppingcart.py` - E-commerce Redis implementation with catalog and shopping cart
- `redis-with-sql.py` - Redis integration with SQL databases
- `test-pyodbc.py` - PYODBC database connection testing

### LLM Caching Examples
- `redis-LLM-exactcaching.py` - **Enhanced LLM Exact Caching** - Interactive exact match caching with flexible matching and cross-session detection
- `redis-LLM-semantic-caching-cosine.py` - **Enhanced LLM Semantic Caching** - Interactive semantic similarity caching with cosine similarity, detailed logging, and predefined demos
- `test-gpt5.py` - GPT-5 testing implementation

### Pub/Sub Messaging & Rate Limiting
- `redis-Publisher.py` - Redis publisher implementation
- `redis-Subscriber.py` - Redis subscriber implementation
- `redis-counter-ratelimiting.py` - **Rate Limiting & Counters** - Website analytics, API protection, sliding window rate limiting, and real-time counter management

### Vector Search & AI
- `rediSearch-Index-vector-search.py` - Redis search index with vector similarity search

### Geospatial & Location Services
- `redis-geospatial-services.py` - **Location-Based Services** - Comprehensive geospatial functionality including nearby search, distance calculations, delivery coverage, and location recommendations

### Gaming & Entertainment
- `redis-leaderboard-gaming.py` - **Gaming Leaderboards & Rankings** - Multi-game platform with real-time rankings, skill-based matchmaking, tournament management, and player analytics

### Time Series Analysis
- `stock_timeseries_analyzer.py` - **Stock Market Time Series Analyzer** - Complete solution for real stock analysis with Redis TimeSeries Module
- `redis-timeseries-demo.py` - **RedisTimeSeries Demonstration** - Interactive demos of TimeSeries features including downsampling, compaction rules, and aggregations
- `redis-timeseries-test.py` - **Advanced TimeSeries Testing** - Comprehensive testing scenarios for RedisTimeSeries module capabilities
- `run_timeseries_tests.py` - Stock analysis test runner and automation script

### Utility & Configuration Tools
- `verify_redis_port_config.py` - **Redis Port Configuration Validator** - Ensures all scripts use environment variables for Redis connection settings
- `diagnose-sql-connection.py` - **SQL Connection Diagnostics** - Database connectivity troubleshooting and verification tool 


## Prerequisites

Before running the applications in this repository, you need to set up several Azure resources and install required dependencies.

### 1. Download ODBC driver for SQL 
- (https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server?view=sql-server-ver17)


### 2. Azure SQL Database Setup

1. **Create Azure SQL Database** with necessary network connectivity:
   - Create an Azure SQL Database server and database
   - Configure firewall rules to allow connections from your client IP address
   - If running from Azure services, enable "Allow Azure services to access server"
   - For production, use Private Endpoints or VNet integration for secure connectivity

2. **Enable Azure Entra ID Authentication**:
   - Configure Azure Entra ID (formerly Azure AD) authentication for your SQL Server
   - Make sure the user account running VS Code is configured as an Azure Entra ID admin or has appropriate database permissions
   - Test authentication using Azure CLI: `az login` to ensure your credentials are available

### 3. Azure Managed Redis Setup

Create an Azure Managed Redis instance with the following modules enabled:
- **RedisTimeSeries** - Required for time series data storage and analysis
- **RediSearch** - Required for vector search and full-text search capabilities  
- **RedisBloom** - Required for probabilistic data structures (if used)

**Network Connectivity**:
- Configure appropriate firewall rules or Private Endpoints
- Ensure your client can reach the Redis endpoint on the configured port
- For production, use Private Endpoints

### 4. Required Python Packages

Install all required dependencies:



```bash
pip install -r requirements.txt

OR 

pip install redis redis-entraid azure-identity openai pyodbc python-dotenv
pip install numpy pandas requests yfinance scikit-learn
pip install azure-ai-projects azure-ai-inference azure-ai-agents
```

**Core Dependencies**:
- `redis` - Redis Python client
- `redis-entraid` - Azure Entra ID authentication for Redis
- `azure-identity` - Azure authentication library
- `openai` - OpenAI API client (for LLM features)
- `pyodbc` - SQL Server database connectivity
- `python-dotenv` - Environment variable management

**Data Science & Analysis**:
- `numpy` - Numerical computing
- `pandas` - Data manipulation and analysis
- `requests` - HTTP requests for API calls
- `yfinance` - Real stock market data
- `scikit-learn` - Machine learning utilities

**Azure AI Services** (optional, for AI features):
- `azure-ai-projects` - Azure AI project management
- `azure-ai-inference` - Azure AI inference services
- `azure-ai-agents` - Azure AI agent framework

### 4. Stock Market API Keys (Optional)

For real-time stock market data analysis, you can obtain free API keys:

- **Alpha Vantage** (Recommended - Free tier available): [Get API Key](https://www.alphavantage.co/support/#api-key)
  - Free tier: 25 requests/day, 5 requests/minute
  - No credit card required for free tier
- **Polygon.io**: Premium service with free tier
- **Finnhub**: Premium service with free tier
- **Yahoo Finance**: Free (no API key required, used via yfinance library)

### 5. Environment Configuration

Create a `.env` file in the project root with the following configuration:

```env
# Azure SQL Database
sql_server=your-server.database.windows.net
sql_db=your-database-name

# Azure Managed Redis
AZURE_REDIS_HOST=your-redis-instance.redis.cache.windows.net
AZURE_REDIS_PORT=10000

# Azure OpenAI (for LLM features)
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_ENDPOINT=https://your-openai-instance.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-01
deployment=your-chat-model-deployment
embedding_deployment=your-embedding-model-deployment

# Stock Market APIs (optional, for real data)
# Get free Alpha Vantage API key: https://www.alphavantage.co/support/#api-key
# AZURE_OPENAI_API_KEY is for Azure OpenAI (standard naming convention)
ALPHA_VANTAGE_API_KEY=your-alpha-vantage-key
POLYGON_API_KEY=your-polygon-api-key
FINNHUB_API_KEY=your-finnhub-api-key
```

### 6. Authentication Setup

- **Azure CLI**: Run `az login` to authenticate your session
- **Service Principal** (for production): Configure appropriate service principal credentials
- **Managed Identity** (for Azure-hosted applications): Enable system-assigned or user-assigned managed identity

### 6. Network Connectivity Verification

Test connectivity to your Azure resources:

```bash
# Test Azure SQL connectivity
python test-pyodbc.py

# Test Redis connectivity  
python redis-simple-test.py

# Test gpt5 models (used for LLM applications)
python test-gpt5.py


```

### 7. Getting Started

Once prerequisites are complete, we can test diffrent applications of Redis:

1. **Test Redis as cache for Azure SQL**: `python redis-with-sql.py`
2. **Test Redis used in Ecomm - product catalog and shopping cart experience**: `python redis-ecomm-catalog-shoppingcart.py`
3. **Test Redis as cache for LLM prompt and response for exact match of prompt and AI responses from Redis**:  `python redis-LLM-exactcaching.py`
4. **Test Redis as cache for LLM semantic caching with interactive interface**:  `python redis-LLM-semantic-caching-cosine.py`
5.  **Redis as Sub/Pub application**: run `python redis-Subscriber.py` in one session to simulate subscriber waiting for event; then run `python redis-Publisher.py` in a different session to see the notification being received in the subscriber session. 
6. **examine current cached data in Redis** ` python examine-redis-cached-data.py`  
7. **Stock Market Analysis**: Run `python stock_timeseries_analyzer.py --demo` for comprehensive stock analysis
8. **Interactive Analysis**: Execute `python stock_timeseries_analyzer.py --interactive` for hands-on exploration
9. **Test RediSearch and Vector search**: Use `python rediSearch-index-vector-search.py` for AI model response caching
10. **Geospatial Location Services**: Run `python redis-geospatial-services.py` for location-based services including nearby search, distance calculations, and delivery coverage

### 8. Troubleshooting

**Common Issues**:
- **Authentication Errors**: Ensure `az login` is completed and your account has proper permissions
- **Network Connectivity**: Check firewall rules and network security groups
- **Module Errors**: Verify Azure Managed Redis has required modules (RedisTimeSeries, RediSearch) enabled
- **Missing Dependencies**: Run `pip install -r requirements.txt` to ensure all packages are installed

**Verification Commands**:
```bash
# Check Redis modules
python -c "import redis; r=redis.Redis(host='your-host', port=10000, ssl=True); print(r.module_list())"

# Test SQL connection
python -c "import pyodbc; print('ODBC drivers:', [x for x in pyodbc.drivers() if 'SQL' in x])"

# Verify Azure authentication
az account show
```

## Benefits of Azure Managed Redis vs Azure Cache for Redis

Azure offers two Redis solutions, each with distinct advantages. Here's a detailed comparison:

| Feature / Benefit | Azure Managed Redis | Azure Cache for Redis |
|-------------------|-------------------|---------------------|
| **Performance** | Up to 15x higher throughput; lower latency; advanced clustering; supports AI workloads and vector search | High throughput and low latency, but less scalable for advanced workloads |
| **Client Connections** | Up to 15,000 per instance (B0 SKU) | Up to 1,000 per instance (Basic 1GB SKU) |
| **Modules Support** | RedisBloom, RediSearch, RedisTimeSeries, etc. | Limited module support |
| **Authentication** | Managed Identity & Microsoft Entra ID (AAD) | Access keys, AAD integration |
| **Cost Efficiency** | Lower cost per connection; no quorum node overhead; flexible scaling of memory and compute; migration incentives | Higher cost for similar scale; less flexible scaling |
| **Migration** | Native migration tools from Cache for Redis | N/A |
| **Availability** | Up to 99.999%, zone redundant by default | Up to 99.99%, geo-redundancy available |
| **Use Cases** | AI workloads, advanced analytics, real-time apps | Caching, session store, message broker |
| **Management** | Fully managed, automatic patching & scaling | Fully managed, automatic patching & scaling |

### Key Advantages of Azure Managed Redis

- **Enhanced AI Capabilities**: Native support for vector search and AI workloads through RediSearch module
- **Superior Performance**: Significantly higher throughput and more concurrent connections
- **Advanced Modules**: Built-in support for RedisBloom, RediSearch, RedisTimeSeries, and other Redis modules
- **Better Security**: Enhanced authentication with Managed Identity and Microsoft Entra ID integration
- **Cost Optimization**: More cost-effective scaling and reduced operational overhead
- **Seamless Migration**: Purpose-built tools for migrating from Azure Cache for Redis

### Additional Enterprise-Grade Benefits

**Multi-Threading & Performance Excellence**:
- **Shared-Nothing Architecture**: Infinite linear scaling without non-linear overhead
- **Multi-Core Utilization**: Fully leverages multi-core infrastructure by splitting loads across cores
- **Enhanced Connection Management**: Optimized request scheduling and high-performance pipeline execution
- **Sub-Millisecond Performance**: Unparalleled latency across all data types and models
- **Automatic Re-sharding**: Dynamic rebalancing ensures optimal resource utilization

**Advanced Availability & Reliability**:
- **Zone Redundancy by Default**: Built-in zone redundancy for maximum availability
- **Diskless Replication**: Instant failure detection with single-digit-seconds failover
- **Continuous Operations**: High throughput maintained during cluster operations (scaling, upgrades, rebalancing)
- **Active-Active Geo-Distribution**: Global deployment with conflict-free replicated data types (CRDTs)
- **Non-HA Mode Available**: Cost-effective option for development/test environments

**Intelligent Resource Management**:
- **Auto-Tiering**: Flash Optimized tier combines DRAM and SSDs for up to 70% cost savings
- **No Quorum Node Overhead**: All nodes serve as data nodes, improving cost efficiency
- **Flexible Scaling**: Independent scaling of memory and compute resources
- **Performance-Based Tiers**: Choose from Memory Optimized, Balanced, or Compute Optimized configurations

**Enterprise Security & Compliance**:
- **Multi-Layer Security**: Role-based access control, encryption at rest and in transit
- **SOC2, HIPAA, ISO Compliant**: Enterprise-grade compliance certifications
- **CPU Throttling**: Protection against buffer overflows and malicious scripts
- **Advanced ACLs**: Extended access control lists with centralized user role management

**Data Durability & Recovery**:
- **Multiple Persistence Options**: Enhanced storage engine maintains performance under heavy write loads
- **Automated Backup**: Consistent backups across all database shards
- **Fast Cluster Recovery**: Parallel data loading for optimal recovery times
- **Disaster Recovery**: Instant recovery with Active-Active deployments

**Multi-Model Database Capabilities**:
- **Dedicated Engines**: Purpose-built data structures for Search, JSON, Time Series, and Probabilistic data
- **Direct Inter-Module Integration**: Execute complex operations like search on graphs
- **Single Dataset Copy**: Eliminates multiple data copies and reduces memory overhead
- **Triggers and Functions**: Serverless in-database engine with sub-millisecond latency

**Latest Redis Version Support**:
- **Redis 7.4**: Latest Redis version with newest features and performance improvements
- **Enhanced Module Support**: Full compatibility with latest Redis modules
- **JavaScript Programming**: Server-side functions for event-driven processing

## Azure Managed Redis Application Scenarios

Azure Managed Redis provides powerful capabilities for various real-world applications. Here are key scenarios where Redis excels:

### 🔄 1. Distributed Messaging and Pub/Sub
Redis excels at real-time messaging using its native Pub/Sub capabilities. You can build:
- Live notification systems (e.g., chat apps, alerts)
- Event-driven microservices using Redis channels for inter-service communication
- IoT telemetry pipelines where Redis acts as a buffer for high-frequency sensor data

### 🧠 2. Vector Database for AI Workloads
Azure Managed Redis supports vector similarity search via the RediSearch module. You can:
- Store embeddings from Azure OpenAI or other models
- Perform semantic search and KNN queries
- Build context-enabled semantic caches that personalize responses based on user context (e.g., location, role)

#### **Semantic Caching vs RediSearch Vector Database: Key Differences**

This repository demonstrates two distinct approaches to vector similarity search, each optimized for different use cases:

| Aspect | Semantic Caching (`redis-LLM-semantic-caching-cosine.py`) | RediSearch Vector Database (`rediSearch-Index-vector-search.py`) |
|--------|-----------------------------------------------------------|------------------------------------------------------------------|
| **Primary Purpose** | LLM response optimization and cost reduction | General-purpose vector similarity search and knowledge discovery |
| **Search Algorithm** | Manual cosine similarity computation in Python | Redis-native HNSW (Hierarchical Navigable Small World) indexing |
| **Performance** | Suitable for small-to-medium datasets (< 10,000 vectors) | Optimized for large-scale datasets (millions of vectors) |
| **Storage Pattern** | Hash-based with binary embedding fields | Indexed hashes with automatic RedisSearch integration |
| **Query Speed** | O(n) linear scan through cached embeddings | O(log n) sub-millisecond indexed searches |
| **Memory Usage** | Lower overhead, stores embeddings as binary data | Higher memory usage due to HNSW index structures |
| **Use Case Focus** | Educational, diagnostic, LLM cost optimization | Production-scale vector search, recommendation systems |
| **Setup Complexity** | Simple hash storage, no index management | Requires RedisSearch module and index configuration |
| **Scalability** | Limited by Python computation overhead | Horizontally scalable across Redis cluster nodes |
| **TTL Support** | Session-based caching with manual expiration | Built-in TTL with automatic cleanup |
| **Similarity Metrics** | Cosine similarity only | Cosine, L2 (Euclidean), Inner Product (IP) |
| **Index Management** | No indexing required | Automatic real-time indexing |
| **Diagnostics** | Detailed similarity scoring and performance metrics | Cache management tools and query optimization |

#### **When to Use Each Approach:**

**Choose Semantic Caching** (`redis-LLM-semantic-caching-cosine.py`) when:
- ✅ Optimizing LLM API costs through intelligent response caching
- ✅ Learning how vector similarity works under the hood
- ✅ Working with smaller datasets (thousands of cached responses)
- ✅ Need detailed diagnostics and similarity score analysis
- ✅ Building educational or prototype applications
- ✅ Want full control over similarity computation logic

**Choose RediSearch Vector Database** (`rediSearch-Index-vector-search.py`) when:
- ✅ Building production-scale vector search applications
- ✅ Need sub-millisecond query performance
- ✅ Working with large datasets (hundreds of thousands to millions of vectors)
- ✅ Require multiple distance metrics (cosine, L2, inner product)
- ✅ Building recommendation engines or knowledge bases
- ✅ Need automatic indexing and cluster-wide scalability
- ✅ Want Redis-native optimization and enterprise features

#### **Technical Implementation Differences:**

**Semantic Caching Architecture:**
```python
# Manual similarity computation
similarities = []
for cached_key in redis_client.scan_iter("llmcache:*:embedding"):
    cached_embedding = get_cached_embedding(cached_key)
    similarity = cosine_similarity(query_embedding, cached_embedding)
    if similarity >= threshold:
        similarities.append((cached_key, similarity))
```

**RediSearch Vector Database Architecture:**
```python
# Redis-native vector search with HNSW index
vector_query = Query("*=>[KNN 5 @embedding $vector AS score]")
results = redis_client.ft("llm_cache").search(
    vector_query, 
    query_params={"vector": query_embedding_bytes}
)
```

Both approaches showcase Redis as a powerful vector database, with semantic caching focusing on educational value and LLM optimization, while RediSearch demonstrates enterprise-grade vector similarity search capabilities.

### 📊 3. Analytics Acceleration
Using Redis as a BI acceleration layer:
- Connect Redis to Power BI via ODBC for fast querying
- Cache pre-aggregated metrics or dashboards
- Speed up slow-running reports from relational databases

### 🧪 4. Session Store and Feature Flags
Redis is ideal for:
- Session management in web apps (e.g., shopping carts, user preferences)
- Feature flag toggling for A/B testing or staged rollouts
- Rate limiting and access control for APIs

### 🧬 5. Deduplication and Data Ingestion
Redis can be used to:
- Deduplicate incoming data streams before writing to storage
- Buffer ingestion pipelines for ETL or real-time analytics
- Throttle or batch writes to downstream systems

### 🧰 6. Leaderboard and Gaming Scenarios
Redis sorted sets (ZSET) excel at gaming applications with sub-millisecond performance:
- **Real-Time Leaderboards**: Global, seasonal, daily, and weekly rankings with instant updates
- **Multi-Game Support**: Different scoring systems for Battle Royale, Racing, Puzzle, and Strategy games
- **Skill-Based Matchmaking**: Find opponents with similar skill levels and scores for balanced gameplay
- **Tournament Management**: Bracket systems with elimination rounds and prize pools
- **Player Analytics**: Detailed statistics, performance tracking, and achievement systems
- **Live Match Updates**: Real-time score updates during active gameplay sessions

The `redis-leaderboard-gaming.py` script demonstrates a complete gaming platform with 50+ demo players, 4 game types, multiple leaderboard categories, tournament creation, and advanced matchmaking algorithms. Perfect for multiplayer games, esports platforms, or any competitive ranking system requiring instant global rankings.

### 🧱 7. JSON and Time Series Data
With Redis modules like RedisJSON and RedisTimeSeries:
- Store and query structured JSON documents
- Track metrics over time (e.g., CPU usage, user activity)
- Build dashboards or alerting systems

### 🧪 8. Context-Enabled Semantic Caching (CESC)
This advanced pattern combines Redis with OpenAI to:
- Cache responses based on semantic meaning and user context
- Avoid redundant LLM calls while tailoring responses
- Great for enterprise bots or knowledge assistants

### 9. Caching for Databases (Persistent Data Stores)
Redis serves as a high-performance cache layer to:
- Reduce database load and improve application response times
- Cache frequently accessed queries and results
- Implement write-through or write-behind caching patterns

### 🌍 10. Geospatial Services and Location Intelligence
Redis provides powerful geospatial capabilities for location-based applications:
- **Nearby Search**: Find restaurants, stores, or services within a specified radius using `GEORADIUS`
- **Distance Calculations**: Calculate precise distances between locations using `GEODIST`
- **Delivery Coverage**: Analyze delivery zones and optimize logistics operations
- **Location-Based Recommendations**: Personalized suggestions based on user location and preferences
- **Real-Time Location Tracking**: Track vehicles, assets, or users with sub-meter precision
- **Geofencing**: Create virtual boundaries and trigger events when locations cross them

The `redis-geospatial-services.py` script demonstrates a complete location services platform with:
- Interactive Seattle demo data (restaurants, stores, delivery hubs, landmarks)
- Nearby location search with customizable radius
- Multi-point distance calculations and route optimization
- Delivery coverage analysis for logistics
- Personalized recommendations with location scoring
- Performance metrics and Redis command examples

Perfect for building ride-sharing apps, food delivery services, asset tracking systems, or any location-aware application requiring real-time spatial queries.

## Redis Commands Reference

### Core Redis Commands

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `hset(name, mapping={...})`             | `redis_client.hset(f"product:{pid}", mapping=data)`                                                                                   | Sets multiple fields in a hash (used to store product details like `name`, `price`, `stock`).                                   |
| `hget(name, key)`                       | `redis_client.hget(f"product:{product_id}", "stock")`                                                                                 | Gets the value of a single field from a hash (used to retrieve specific product attributes like stock).                         |
| `keys(pattern)`                         | `redis_client.keys("product:*")` / `redis_client.keys("llmcache:*")`                                                                 | Returns all keys matching a given pattern (used to list all products in the catalog or cached entries).                         |
| `hgetall(name)`                         | `redis_client.hgetall(f"product:{pid}")` / `binary_client.hgetall(key)`                                                              | Gets all fields and values from a hash (used to read product data, cart details, or cached entries).                            |
| `hincrby(name, key, amount)`            | `redis_client.hincrby(f"cart:{user_id}", product_id, quantity)` <br> and <br> `redis_client.hincrby(f"product:{pid}", "stock", -qty)` | Increments (or decrements if negative) a numeric field in a hash (used to update cart quantities and adjust stock at checkout). |
| `delete(name)` / `exists(name)`         | `redis_client.delete(cart_key)` / `redis_client.exists(cache_key)`                                                                    | Deletes a key from Redis / Checks if a key exists (used for cache validation and cleanup).                                      |
| `get(name)` / `setex(name, ttl, value)` | `redis_client.get(key)` / `redis_client.setex(key, ttl, json.dumps(response))`                                                       | `get` retrieves a string value. `setex` sets a value with an expiration time (TTL). Used extensively in LLM caching.          |
| `set(name, value)`                      | `r.set("Message", "Hello, The cache is working with Python!")`                                                                       | Sets a simple string value in Redis (used in basic testing and simple key-value storage).                                       |
| `ping()`                                | `r.ping()`                                                                                                                            | Tests connectivity to Redis server, returns True if connection is successful (used for health checks).                          |
| `type(name)`                            | `redis_client.type(key)`                                                                                                              | Returns the data type of a key (string, hash, list, etc.) - used in data examination utilities.                                 |
| `scan_iter(pattern)`                    | `redis_client.scan_iter("llmcache:*:embedding")`                                                                                      | Iterates over keys matching a pattern without blocking Redis (used for efficient key scanning in semantic caching).            |
| `expire(name, seconds)` / `ttl(name)`   | `redis_client.expire(key, ttl_seconds)` / `redis_client.ttl(key)`                                                                     | Sets expiration time / Gets remaining TTL in seconds (used for cache management and diagnostics).                               |

### Pub/Sub Commands

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `publish(channel, message)`             | `redis_client.publish(channel, payload)`                                                                                              | Publishes a message to a Redis channel (used in pub/sub messaging system).                                                      |
| `pubsub()`                              | `pubsub = redis_client.pubsub()`                                                                                                      | Creates a pub/sub object for subscribing to channels (used to receive published messages).                                       |
| `subscribe(channels)`                   | `pubsub.subscribe(**{channel: message_handler})`                                                                                      | Subscribes to one or more channels with message handlers (used in message subscription system).                                  |
| `run_in_thread()`                       | `thread = pubsub.run_in_thread(sleep_time=0.001)`                                                                                     | Runs the pub/sub listener in a separate thread (used to keep subscription active while doing other work).                       |
| `stop()` / `close()`                    | `thread.stop()` / `r.close()`                                                                                                         | Stops a pub/sub thread listener / Closes Redis connection (used for cleanup).                                                   |

### Module Commands

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `module_list()`                         | `redis_client.module_list()`                                                                                                          | Lists all loaded Redis modules (used to check if RedisSearch, RedisTimeSeries, etc. are available).                           |
| `execute_command(cmd, *args)`           | `redis_client.execute_command("TS.ADD", key, timestamp, value)`                                                                       | Executes raw Redis commands (used for module-specific commands like TimeSeries operations).                                     |

### RedisSearch Commands (RediSearch Module)

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `ft(index).info()`                      | `redis_client.ft("llm_cache").info()`                                                                                                 | Gets information about a search index (used to check if a RedisSearch index exists).                                            |
| `ft(index).create_index()`              | `redis_client.ft("llm_cache").create_index(fields=schema, definition=IndexDefinition(...))`                                          | Creates a new search index with specified schema (used for vector similarity search in semantic caching).                       |
| `ft(index).search()`                    | `search_client.ft("llm_cache").search(vector_query, query_params={"vector": embedding_bytes})`                                       | Performs vector similarity search using KNN queries (used to find semantically similar cached LLM responses).                   |
| `ft(index).dropindex()`                 | `redis_client.ft("llm_cache").dropindex()`                                                                                            | Drops an existing search index (used for index management and cleanup).                                                          |

### RedisTimeSeries Commands (RedisTimeSeries Module)

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `TS.CREATE`                             | `redis_client.execute_command("TS.CREATE", key, "RETENTION", 86400000)`                                                              | Creates a new time series with optional retention policy (used for stock prices, sensor data, metrics).                        |
| `TS.ADD`                                | `redis_client.execute_command("TS.ADD", key, timestamp, value)`                                                                       | Adds a timestamp-value pair to a time series (used for real-time data ingestion).                                               |
| `TS.GET`                                | `redis_client.execute_command("TS.GET", key)`                                                                                         | Gets the latest timestamp-value pair from a time series (used for current value retrieval).                                     |
| `TS.RANGE`                              | `redis_client.execute_command("TS.RANGE", key, start_ts, end_ts, "AGGREGATION", "AVG", bucket_size)`                                | Retrieves time series data within a time range with optional aggregation (used for analytics and visualization).               |
| `TS.INFO`                               | `redis_client.execute_command("TS.INFO", key)`                                                                                        | Gets metadata about a time series (retention, labels, sample count, etc.).                                                      |
| `TS.CREATERULE`                         | `redis_client.execute_command("TS.CREATERULE", source_key, dest_key, "AGGREGATION", "AVG", 3600000)`                                | Creates aggregation rules between time series (used for automatic downsampling and rollups).                                    |
| `TS.DELETERULE`                         | `redis_client.execute_command("TS.DELETERULE", source_key, dest_key)`                                                                | Deletes an aggregation rule (used for rule management).                                                                          |
| `TS.MGET`                               | `redis_client.execute_command("TS.MGET", "FILTER", "symbol=AAPL")`                                                                   | Gets latest values from multiple time series matching a filter (used for multi-stock analysis).                                 |
| `TS.MRANGE`                             | `redis_client.execute_command("TS.MRANGE", start_ts, end_ts, "FILTER", "type=sensor")`                                              | Gets time range data from multiple time series with filtering (used for comparative analytics).                                  |

### Geospatial Commands

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `GEOADD`                                | `redis_client.geoadd("locations", longitude, latitude, name)`                                                                        | Adds geospatial items (longitude, latitude, name) to a sorted set (used to store location data).                               |
| `GEORADIUS`                             | `redis_client.georadius("locations", longitude, latitude, radius, unit="km", withdist=True, count=10)`                              | Finds members within a given radius from a point (used for nearby location search).                                             |
| `GEORADIUSBYMEMBER`                     | `redis_client.georadiusbymember("locations", member_name, radius, unit="km", withdist=True)`                                        | Finds members within a radius from an existing member (used for location-based recommendations).                                |
| `GEODIST`                               | `redis_client.geodist("locations", member1, member2, unit="km")`                                                                     | Returns the distance between two members (used for distance calculations and routing).                                          |
| `GEOPOS`                                | `redis_client.geopos("locations", member1, member2)`                                                                                 | Returns longitude and latitude of members (used to retrieve stored coordinates).                                                |
| `GEOHASH`                               | `redis_client.geohash("locations", member1, member2)`                                                                                | Returns geohash strings for members (used for location encoding and approximate distance calculations).                         |

### Sorted Set (ZSET) Commands for Leaderboards

| Redis Command                           | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `ZADD`                                  | `redis_client.zadd("leaderboard:global:battle_royale", {player_id: score})`                                                         | Adds or updates player score in leaderboard (used for score updates and new player entries).                                   |
| `ZREVRANGE`                             | `redis_client.zrevrange("leaderboard:global:battle_royale", 0, 9, withscores=True)`                                                | Gets top players in descending score order (used for displaying leaderboards).                                                 |
| `ZREVRANK`                              | `redis_client.zrevrank("leaderboard:global:battle_royale", player_id)`                                                              | Gets player's rank (0-based, highest score = rank 0) (used for showing player position).                                       |
| `ZSCORE`                                | `redis_client.zscore("leaderboard:global:battle_royale", player_id)`                                                                | Gets player's current score (used for score retrieval and comparisons).                                                        |
| `ZCARD`                                 | `redis_client.zcard("leaderboard:global:battle_royale")`                                                                            | Gets total number of players in leaderboard (used for calculating percentiles).                                                |
| `ZRANGEBYSCORE`                         | `redis_client.zrangebyscore("leaderboard:global:battle_royale", min_score, max_score, withscores=True)`                            | Gets players within a score range (used for skill-based matchmaking).                                                          |
| `ZREM`                                  | `redis_client.zrem("leaderboard:global:battle_royale", player_id)`                                                                  | Removes player from leaderboard (used for player deletion or season resets).                                                   |
| `ZINCRBY`                               | `redis_client.zincrby("leaderboard:global:battle_royale", increment, player_id)`                                                    | Increments player's score by specified amount (used for bonus points or penalty adjustments).                                  |

### Advanced Caching Patterns

| Pattern                                 | Usage in Code                                                                                                                         | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| **Exact LLM Caching**                  | `make_cache_key(messages)` with normalized content (case-insensitive, punctuation-ignored)                                          | Advanced LLM response caching with flexible matching for identical semantic queries.                                            |
| **Semantic Caching**                   | Vector embeddings + cosine similarity search using RedisSearch                                                                       | Cache similar queries based on semantic meaning rather than exact text match.                                                   |
| **SQL + Redis Integration**            | `redis_client.setex(cache_key, 60, json.dumps(sql_result))`                                                                          | Hybrid caching layer combining SQL database queries with Redis performance acceleration.                                        |
| **Time Series Analytics**              | Stock price analysis with technical indicators (RSI, moving averages, trading signals)                                              | Financial data analysis using RedisTimeSeries for real-time market data processing.                                             |
| **Pub/Sub + JSON**                     | `redis_client.publish(channel, json.dumps({"type": "order", "data": order_data}))`                                                  | Real-time messaging with structured JSON payloads for event-driven architectures.                                               |
| **Geospatial Services**                | Location storage with `GEOADD`, nearby search with `GEORADIUS`, distance calculation with `GEODIST`                                 | Location-based services with real-time spatial queries for nearby search, delivery coverage, and personalized recommendations.    |
| **Gaming Leaderboards**                | Player rankings with `ZADD`, top players with `ZREVRANGE`, player rank with `ZREVRANK`, score retrieval with `ZSCORE`            | Real-time gaming leaderboards with multiple ranking types, skill-based matchmaking, tournament management, and player analytics.   |

### Environment Configuration (Updated)

All scripts now use centralized environment variable configuration:

```bash
# Azure Managed Redis (Required)
AZURE_REDIS_HOST=your-redis-instance.redis.cache.windows.net
AZURE_REDIS_PORT=10000

# Azure SQL Database (Required for SQL integration)
sql_server=your-server.database.windows.net
sql_db=your-database-name

# Azure OpenAI (Required for LLM features)
AZURE_OPENAI_API_KEY=your-openai-api-key
AZURE_OPENAI_ENDPOINT=https://your-openai-instance.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-01
deployment=your-chat-model-deployment
embedding_deployment=your-embedding-model-deployment

# Stock Market APIs (Optional for real data)
ALPHA_VANTAGE_API_KEY=your-alpha-vantage-key
POLYGON_API_KEY=your-polygon-api-key
FINNHUB_API_KEY=your-finnhub-api-key
```

### New Interactive Features

| Script                                  | Interactive Features                                                                                                                  | Description                                                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| **redis-LLM-exactcaching.py**          | Interactive queries, predefined demos, flexible cache matching (case-insensitive, punctuation-ignored)                             | Enhanced LLM caching with cross-session cache detection and educational messaging.                                              |
| **redis-LLM-semantic-caching-cosine.py** | Interactive menu system, real-time similarity threshold adjustment, detailed logging, predefined demo scenarios, session management | Enhanced semantic caching with comprehensive diagnostics showing embedding generation, similarity scores, and performance metrics. |
| **redis-with-sql.py**                  | Automated cache testing with session analytics and TTL expiration simulation                                                         | SQL + Redis integration with detailed cache behavior analysis and performance metrics.                                          |
| **rediSearch-Index-vector-search.py**  | Vector similarity search, dynamic caching with TTL, cache management commands                                                        | Comprehensive vector search demonstration with binary data handling and TTL support.                                            |
| **stock_timeseries_analyzer.py**       | Consolidated real-time stock analysis with 100% authentic market data from multiple API sources and TimeSeries storage             | Professional stock market analysis with technical indicators, trading signals, and comprehensive time series analytics.        |
| **redis-timeseries-demo.py**           | Time series data ingestion, aggregation rules, and real-time analytics                                                              | Complete RedisTimeSeries capabilities demonstration with IoT sensor simulation.                                                 |
| **redis-geospatial-services.py**       | Interactive location services, nearby search, distance calculations, delivery coverage analysis, personalized recommendations      | Complete geospatial services platform with Seattle demo data, real-time location queries, and comprehensive location intelligence. |
| **redis-leaderboard-gaming.py**        | Multi-game leaderboards, real-time rankings, skill-based matchmaking, tournament management, live match simulation, player profiles | Comprehensive gaming platform with 4 game types, global/seasonal/daily rankings, tournament brackets, and performance analytics.   |

### Production-Ready Features Added

- ✅ **Environment Variable Management**: All configurations centralized in `.env` files
- ✅ **Azure Entra ID Authentication**: Secure authentication for Redis and SQL connections  
- ✅ **Error Handling & Diagnostics**: Comprehensive error messages and troubleshooting guidance
- ✅ **Cross-Session Cache Detection**: Redis cache persistence across Python sessions
- ✅ **Flexible Cache Matching**: Case-insensitive and punctuation-agnostic LLM caching
- ✅ **Real Market Data Integration**: 100% authentic stock data with multiple API fallbacks
- ✅ **Performance Analytics**: Detailed timing, cache hit rates, and cost analysis
- ✅ **TTL Management**: Automatic cache expiration with configurable time-to-live settings
- ✅ **Module Verification**: Automatic checking for required Redis modules (RedisTimeSeries, RediSearch)

## Enhanced Redis Cache Data Examination Tool

The `examine-redis-cached-data.py` script has been completely rewritten with advanced analytical capabilities for comprehensive Redis cache inspection and data retrieval.

### 🔍 **Core Functions**

#### **1. Key Counting & Analysis**
```python
count_keys()                    # Count total keys in Redis
group_keys_by_type()           # Group by Redis data type and key patterns
```

**Features:**
- Total key count with performance metrics
- Grouping by Redis data types (string, hash, list, set, zset)
- Pattern-based grouping (llmcache:*, SQL:*, etc.)
- Sample key display for each group

#### **2. Key Listing & Search**
```python
list_all_keys("*", limit=20)           # List all keys with optional filtering
search_keys_by_pattern("llmcache:*")   # Search by Redis patterns
```

**Features:**
- Pattern-based filtering (`llmcache:*`, `SQL:*`, etc.)
- TTL information display (expiration times)
- Content preview for each key
- Configurable result limits for large datasets

#### **3. Data Retrieval & Decoding**
```python
get_value_by_key("specific_key_id")    # Get complete value for a key
decode_embedded_data("key_with_embedding")  # Decode binary/encoded data
```

**Features:**
- **Complete Value Retrieval**: Full content display for any Redis key
- **Metadata Display**: Key type, TTL, size information
- **Multi-format Support**: Handles all Redis data types (string, hash, list, set, zset)
- **Smart JSON Parsing**: Automatic JSON detection and pretty-printing
- **Binary Data Handling**: Decodes embeddings and encoded content

#### **4. Vector Embedding Analysis**
The tool automatically detects and decodes vector embeddings stored as binary data:

```python
decode_embedded_data("llmcache:message123:embedding")
```

**Embedding Features:**
- **Float32 Vector Detection**: Automatically identifies vector embeddings
- **Dimension Analysis**: Shows vector length and sample values
- **Binary Data Inspection**: Hex display for non-vector binary data
- **Base64 Decoding**: Handles Base64-encoded content
- **Numpy Integration**: Uses numpy for efficient binary data processing

### 🚀 **Interactive Explorer Mode**

The script includes a full command-line interface for real-time cache exploration:

```bash
python examine-redis-cached-data.py
```

**Available Commands:**
```
Commands:
  count         - Count total keys in Redis
  group         - Group keys by type and pattern
  list [pattern] [limit] - List keys (default: all, limit: 20)
  get <key>     - Get complete value for specific key
  decode <key>  - Decode embedded/encoded data
  search <pattern> - Search keys by Redis pattern (* wildcards)
  contains <text> - Find keys containing text (case-insensitive)
  help          - Show command help
  quit/exit     - Exit explorer
```

### 💡 **Usage Examples**

#### **Basic Cache Overview:**
```bash
🔍 Enter command: count
📊 Total Keys in Redis: 1,247

🔍 Enter command: group
📋 By Redis Data Type:
   STRING: 892 keys
      - llmcache:user123:message456:response
      - SQL:products:cache_key_789
      - ...
   HASH: 355 keys
      - cart:user789
      - product:12345
      - ...
```

#### **Search for Specific Data:**
```bash
🔍 Enter command: search llmcache:*:embedding
Found 156 keys:
  1. llmcache:user123:message456:embedding (string, TTL: 3600s)
  2. llmcache:user789:message012:embedding (string, No expiration)
  ...

🔍 Enter command: contains stock
Found 23 keys containing 'stock':
  1. stock:AAPL:2024-10-01 (hash)
  2. stock_timeseries_analyzer:MSFT (string)
  3. timeseries:stock_prices:GOOGL (string)
  ...

🔍 Enter command: search stock:*
No keys found matching pattern: stock:*

💡 Suggestions:
   Try: *stock* (contains 'stock')
   Try: stock:* (starts with 'stock:')
   Try: *:stock (ends with ':stock')

🔤 Case-insensitive matches found:
   - STOCK:AAPL:latest
   - real_stock_data:TSLA
```

#### **Examine LLM Cache Response:**
```bash
🔍 Enter command: get llmcache:user123:message456:response

📋 Key Metadata:
   Key: llmcache:user123:message456:response
   Type: string
   TTL: 3542s

📝 String Value:
   Raw: {"id":"chatcmpl-123","content":"This is the cached LLM response..."}

📄 Parsed JSON:
{
  "id": "chatcmpl-123",
  "content": "This is the cached LLM response...",
  "model": "gpt-4",
  "usage": {
    "total_tokens": 45
  }
}
```

#### **Examine Hash with Mixed Binary/Text Data:**
```bash
🔍 Enter command: get llmcache:user123:message456

📋 Key Metadata:
   Key: llmcache:user123:message456
   Type: hash
   TTL: No expiration

🗂️ Hash Analysis (Binary Mode):
   Total fields: 3

📝 Text Fields (2):
   message:
      {"content": "What is machine learning?", "role": "user"}
   response:
      {"id": "chatcmpl-456", "content": "Machine learning is..."}

🔢 Binary Fields (1):
   embedding: 6144 bytes
      🧮 Vector Embedding (1536 dimensions)
      Sample values: [0.0234, -0.1456, 0.0892, -0.0334, 0.1123]
      Min: -0.234567, Max: 0.345678
      Mean: 0.001234, Std: 0.123456
```

#### **Decode Vector Embeddings:**
```bash
🔍 Enter command: decode llmcache:user123:message456:embedding

🧮 Vector Embedding:
   Dimensions: 1536
   Sample values: [0.0234, -0.1456, 0.0892, -0.0334, 0.1123]
   Data type: float32
   Shape: (1536,)
```

### 🔧 **Technical Features**

#### **Dual Redis Client Architecture:**
- **Text Client** (`decode_responses=True`): For JSON and string data
- **Binary Client** (`decode_responses=False`): For embeddings and binary data
- **Binary-First Processing**: Prioritizes binary client to prevent UTF-8 decode errors

#### **Smart Data Detection:**
- **JSON Auto-parsing**: Automatically detects and formats JSON data
- **Vector Embedding Recognition**: Identifies float32 arrays as embeddings
- **Binary vs Text Classification**: Handles mixed data types intelligently
- **Base64 Decoding**: Processes Base64-encoded content
- **Mixed Hash Handling**: Processes hash fields individually for binary/text content
- **Case-Insensitive Search**: Automatic fallback for case-insensitive key matching

#### **Enhanced Search Capabilities:**
- **Pattern Suggestions**: Provides search pattern suggestions when searches fail
- **Contains Search**: Case-insensitive text matching across all keys
- **Smart Fallbacks**: Automatic case-insensitive matching for failed exact searches
- **TTL Display**: Shows expiration information for all keys

#### **Error Handling:**
- **Field-Level Processing**: Handles binary/text decode errors per hash field
- **Graceful Degradation**: Falls back to alternative clients when decode fails
- **UTF-8 Error Prevention**: Binary-first approach prevents codec errors
- **Connection Recovery**: Automatic diagnostics and recovery suggestions
- **User-Friendly Messages**: Clear error messages with troubleshooting hints

### 📊 **Key Pattern Analysis**

The tool automatically recognizes common Redis patterns used in this repository:

| Pattern | Description | Example Keys |
|---------|-------------|--------------|
| `llmcache:*:response` | LLM cached responses | `llmcache:user123:msg456:response` |
| `llmcache:*:embedding` | Vector embeddings | `llmcache:user123:msg456:embedding` |
| `SQL:*` | SQL query cache | `SQL:products:SELECT_*_FROM_products` |
| `cart:*` | Shopping cart data | `cart:user789` |
| `product:*` | Product catalog | `product:12345` |
| `stock:*` | Stock market data | `stock:AAPL:2024-10-01` |

### 🛠️ **Programmatic Usage**

### 🔧 **Advanced Search Examples:**

```bash
# Find all stock-related keys (case-insensitive)
🔍 Enter command: contains stock

# Traditional Redis patterns
🔍 Enter command: search llmcache:*:embedding
🔍 Enter command: search SQL:*

# When searches fail, get smart suggestions
🔍 Enter command: search aapl
💡 Suggestions:
   Try: *aapl* (contains 'aapl')
   Try: aapl:* (starts with 'aapl:')
🔤 Case-insensitive matches found:
   - stock:AAPL:2024-10-01
   - real_stock_data:AAPL
```

### 🛠️ **Programmatic Usage**

The script can also be imported and used programmatically:

```python
from examine_redis_cached_data import (
    count_keys, get_value_by_key, decode_embedded_data,
    find_keys_containing, search_keys_by_pattern
)

# Get cache statistics
total_keys = count_keys()

# Find keys containing specific text
stock_keys = find_keys_containing("stock")
llm_keys = find_keys_containing("llmcache")

# Retrieve specific cached response
response_data = get_value_by_key("llmcache:user123:message456:response")

# Decode vector embedding with full statistics
embedding_data = decode_embedded_data("llmcache:user123:message456:embedding")

# Pattern-based searches
all_embeddings = search_keys_by_pattern("llmcache:*:embedding")
```

This enhanced tool provides comprehensive Redis cache inspection capabilities with robust binary data handling and intelligent search features, making it essential for debugging, optimization, and understanding your Redis data patterns.

## 📈 Consolidated Stock Market Time Series Analysis

The `stock_timeseries_analyzer.py` script provides a complete solution for real-time stock market analysis using Azure Managed Redis TimeSeries. This consolidated script combines all time series functionality with a focus on financial data analysis.

### 🚀 **Key Features**

#### **Real Market Data Integration**
- **Multiple Data Sources**: Alpha Vantage, Polygon.io, Finnhub, Yahoo Finance with intelligent fallback
- **100% Authentic Data**: No synthetic data - only real market information
- **Automatic Failover**: Seamlessly switches between APIs when sources are unavailable
- **Demo Mode**: Realistic demo data when APIs are not configured

#### **Redis TimeSeries Storage**
- **Optimized Storage**: Efficient time series data structure for stock metrics
- **Multi-Metric Support**: Stores OHLC (Open, High, Low, Close) and Volume data
- **Long-Term Retention**: 1-year data retention with configurable policies
- **Metadata Management**: Comprehensive data source and update tracking

#### **Technical Analysis**
- **Moving Averages**: SMA(5), SMA(10), SMA(20) calculations
- **Volatility Analysis**: Standard deviation-based volatility metrics
- **Support/Resistance**: Automatic support and resistance level detection
- **Volume Analysis**: Volume ratio and trend analysis
- **Price Momentum**: Price change calculations and percentage movements

### 🎯 **Usage Modes**

#### **Single Stock Analysis**
```bash
# Full analysis with technical indicators
python stock_timeseries_analyzer.py AAPL

# Basic analysis (faster, essential metrics only)
python stock_timeseries_analyzer.py MSFT basic

# Specific stock with full analysis
python stock_timeseries_analyzer.py GOOGL full
```

#### **Demo Mode**
```bash
# Analyze multiple major stocks
python stock_timeseries_analyzer.py --demo
```
**Output Example:**
```
📊 Demo Summary
===============
AAPL: $175.43 (Alpha Vantage)
MSFT: $335.67 (Polygon.io)
GOOGL: $138.92 (Yahoo Finance)
AMZN: $127.81 (Finnhub)
TSLA: $240.15 (Demo Data)
```

#### **Interactive Mode**
```bash
# Start interactive analysis session
python stock_timeseries_analyzer.py --interactive
```

**Interactive Commands:**
```
📊 Enter command: analyze AAPL full
📊 Enter command: demo
📊 Enter command: list
📊 Enter command: help
```

### 📊 **Analysis Output Example**

```bash
📈 Analysis Results for AAPL
==================================================
💰 Latest Price: $175.43
📅 Date: 2024-10-01
📊 Data Points: 30
📡 Source: Alpha Vantage

📊 Technical Indicators:
   📈 SMA(5): $174.85
   📈 SMA(10): $173.92
   📈 SMA(20): $172.15
   📈 Change: +$2.15 (+1.2%)
   🌊 Volatility: 2.34%
   📈 Volume Ratio: 1.45x
   🔽 Support: $170.25
   🔼 Resistance: $178.90

⚡ Performance:
   Analysis Time: 1.23s
   Processing Rate: 24 points/sec
```

### 🔧 **Configuration & Setup**

#### **Environment Variables**
```properties
# Required
AZURE_REDIS_HOST=your-redis.eastus.redis.azure.net
AZURE_REDIS_PORT=10000

# Optional - Stock Market APIs (for real data)
ALPHA_VANTAGE_API_KEY=your-alpha-vantage-key
POLYGON_API_KEY=your-polygon-key
FINNHUB_API_KEY=your-finnhub-key
```

#### **Redis TimeSeries Key Structure**
```
stock:AAPL:close     # Closing prices time series
stock:AAPL:high      # High prices time series  
stock:AAPL:low       # Low prices time series
stock:AAPL:volume    # Volume time series
stock:AAPL:metadata  # Stock metadata and source info
```

### 📈 **Time Series Commands Integration**

The analyzer uses Redis TimeSeries commands for efficient data storage and retrieval:

```python
# Create time series with retention policy
redis_client.execute_command(
    "TS.CREATE", "stock:AAPL:close",
    "RETENTION", 86400000 * 365,  # 1 year
    "LABELS", "symbol", "AAPL", "metric", "close"
)

# Add real-time stock data
redis_client.execute_command(
    "TS.ADD", "stock:AAPL:close", timestamp, price
)

# Query time range with aggregation
redis_client.execute_command(
    "TS.RANGE", "stock:AAPL:close", start_time, end_time,
    "AGGREGATION", "AVG", 3600000  # Hourly averages
)

# Multi-stock analysis
redis_client.execute_command(
    "TS.MGET", "FILTER", "symbol=AAPL"
)
```

### 🎛️ **Advanced Features**

#### **Performance Monitoring**
- **Processing Metrics**: Data points per second analysis
- **API Response Times**: Source performance tracking
- **Cache Hit Rates**: Redis TimeSeries efficiency metrics
- **Error Handling**: Comprehensive fallback and recovery

#### **Data Quality Assurance**
- **Source Verification**: Tracks data source for each point
- **Timestamp Validation**: Ensures chronological data integrity
- **Price Validation**: Detects and handles anomalous price movements
- **Volume Validation**: Identifies unusual trading volume patterns

#### **Extensibility**
- **Modular Design**: Easy to add new technical indicators
- **API Integration**: Simple to add new data sources
- **Custom Analysis**: Framework for custom stock analysis functions
- **Export Capabilities**: Data export for external analysis tools

### 🔍 **Integration with examine-redis-cached-data.py**

Use the enhanced Redis cache examination tool to inspect stored time series data:

```bash
# List all stock time series
🔍 Enter command: contains stock

# Get specific stock data
🔍 Enter command: ts stock:AAPL:close

# Show all time series patterns
🔍 Enter command: tslist
```

This consolidated solution provides a complete stock market analysis platform using Azure Managed Redis TimeSeries, from data ingestion to advanced technical analysis, all optimized for production use.

## Usage Examples

### Basic Redis Operations
For basic Redis operations and connection testing, use:
```bash
python redis-simple-test.py
```
This script demonstrates fundamental Redis operations including connection setup, basic key-value operations, and Azure Entra ID authentication.

### Pub/Sub Pattern
- Use `redis-Publisher.py` to publish messages
- Use `redis-Subscriber.py` to subscribe to channels

### Caching Strategies
- **Exact Caching**: See `redis-LLM-exactcaching.py`
- **Semantic Caching**: See `redis-LLM-semantic-caching-cosine.py`

## RedisSearch: Vector Similarity and Full-Text Search

RedisSearch is a powerful Redis module that enables vector similarity search and full-text search capabilities. This is essential for AI workloads, semantic caching, and advanced search operations.

### Setting Up RedisSearch

#### 1. Verify RedisSearch Module
First, check if the RedisSearch module is loaded:

```python
import redis
redis_client = redis.Redis(host='your-host', port=10000, ssl=True)
modules = redis_client.module_list()
for module in modules:
    print(f"  - {module}")  # Should show RediSearch in the list
```

#### 2. Define Enhanced Index Schema
Create a comprehensive schema for LLM caching with optimized HNSW parameters:

```python
from redis.commands.search.field import VectorField, TextField
from redis.commands.search.index_definition import IndexDefinition, IndexType

DIM = 1536  # Embedding dimensions (text-embedding-3-small = 1536)

schema = (
    TextField("query", weight=2.0),    # Original query text (higher weight)
    TextField("response"),             # LLM response
    TextField("model"),                # Model used
    TextField("timestamp"),            # When cached
    VectorField("embedding",
                "HNSW",               # Hierarchical Navigable Small World algorithm
                {
                    "TYPE": "FLOAT32",
                    "DIM": DIM,
                    "DISTANCE_METRIC": "COSINE",
                    "INITIAL_CAP": 1000,        # Initial capacity
                    "M": 16,                    # Connections per node
                    "EF_CONSTRUCTION": 200,     # Dynamic candidate list size
                }
    ),
)
```

#### 3. Create Search Index with Error Handling
```python
def create_index():
    try:
        redis_client.ft("llm_cache").info()  # Check if index exists
        print("✅ Index 'llm_cache' already exists")
        return True
    except:
        print("🔨 Creating new index 'llm_cache'...")
        try:
            redis_client.ft("llm_cache").create_index(
                fields=schema,
                definition=IndexDefinition(
                    prefix=["llmcache:"], 
                    index_type=IndexType.HASH
                )
            )
            print("✅ Index 'llm_cache' created successfully")
            return True
        except Exception as e:
            print(f"❌ Error creating index: {e}")
            return False
```

#### 4. Cache LLM Responses with TTL Support
Store LLM responses with optional expiration times and proper binary data handling:

```python
def cache_llm_response(query, response, model_name=None, ttl_seconds=None):
    # Generate embedding
    embedding = get_embedding(query)
    key = f"llmcache:{hashlib.md5(query.encode()).hexdigest()[:10]}"
    
    # Use separate clients for text and binary data
    binary_client = redis.Redis(host=host, port=port, ssl=True, 
                               decode_responses=False, credential_provider=creds)
    
    # Store text fields
    text_fields = {
        "query": query,
        "response": response,
        "model": model_name or "default",
        "timestamp": str(int(time.time() * 1000))
    }
    redis_client.hset(key, mapping=text_fields)
    
    # Store binary embedding separately
    binary_client.hset(key.encode('utf-8'), b"embedding", 
                      np.array(embedding, dtype=np.float32).tobytes())
    
    # Set TTL if specified
    if ttl_seconds:
        redis_client.expire(key, ttl_seconds)
        print(f"✅ Cached with TTL: {ttl_seconds}s")
    else:
        print(f"✅ Cached permanently")
```

### Vector Similarity Search

#### Performing Vector Searches with Binary Data Handling
```python
def search_similar_queries(query, top_k=5, similarity_threshold=0.8):
    query_embedding = get_embedding(query)
    
    # Use binary client for vector search
    search_client = redis.Redis(host=host, port=port, ssl=True,
                               decode_responses=False, credential_provider=creds)
    
    # Create vector search query
    vector_query = Query(f"*=>[KNN {top_k} @embedding $vector AS score]") \
        .sort_by("score") \
        .paging(0, top_k) \
        .return_fields("query", "response", "model", "timestamp", "score") \
        .dialect(2)
    
    # Execute search
    results = search_client.ft("llm_cache").search(
        vector_query,
        query_params={"vector": np.array(query_embedding, dtype=np.float32).tobytes()}
    )
    
    # Process and decode results
    similar_queries = []
    for doc in results.docs:
        similarity = 1 - float(doc.score)  # Convert distance to similarity
        if similarity >= similarity_threshold:
            similar_queries.append({
                "query": doc.query.decode('utf-8'),
                "response": doc.response.decode('utf-8'),
                "model": doc.model.decode('utf-8'),
                "timestamp": doc.timestamp.decode('utf-8'),
                "similarity": round(similarity, 4)
            })
    
    return similar_queries
```

### Interactive Demo Features

The `rediSearch-Index-vector-search.py` includes a comprehensive interactive demo with:

- **Real-time Vector Search**: Enter queries to find similar cached responses
- **Dynamic Caching**: Add new entries with custom TTL values
- **Smart Recommendations**: Automatic similarity-based response suggestions
- **Cache Management**: List, inspect, and manage cached entries

#### Demo Commands:
- `cache <query>` - Cache new query with optional TTL
- `list` - Show all cached entries with metadata
- `clear` - Clear screen
- `help` - Show available commands
- `quit`/`exit` - Exit demo

### Advanced Features

#### TTL Management
```python
# Cache with 1 hour expiration
cache_llm_response("What is AI?", response_text, ttl_seconds=3600)

# Cache with 1 day expiration
cache_llm_response("Explain ML?", response_text, ttl_seconds=86400)

# Cache permanently (default behavior)
cache_llm_response("What is Redis?", response_text)
```

#### Binary Data Handling
- **Mixed Data Types**: Seamlessly handles text fields and binary vector embeddings
- **Encoding Safety**: Proper UTF-8 encoding/decoding for text fields
- **Performance**: Optimized binary storage for vector data

### Key RedisSearch Features

- **Vector Similarity Search**: Find semantically similar content using cosine, L2, or inner product metrics
- **Full-Text Search**: Traditional text search with ranking and filtering
- **Hybrid Queries**: Combine vector and text search in a single query
- **Real-Time Indexing**: Automatic indexing as data is added to Redis
- **High Performance**: Sub-millisecond search latency with optimized HNSW parameters
- **Scalability**: Distributed search across Redis cluster nodes
- **TTL Support**: Automatic expiration for cache management

### Use Cases in This Project

1. **Interactive Vector Search** (`rediSearch-Index-vector-search.py`): Complete demonstration with TTL support
2. **Semantic Caching** (`redis-LLM-semantic-caching-cosine.py`): Find similar queries to avoid redundant LLM calls
3. **Real Stock Analysis** (`stock_timeseries_analyzer.py`): Financial time series analysis with real market data
4. **Time Series Demo** (`redis-timeseries-demo.py`): RedisTimeSeries module capabilities
5. **Content Discovery**: Find related documents or responses based on semantic meaning

### Best Practices

- **Choose Appropriate Dimensions**: Match your embedding model's output dimensions (1536 for text-embedding-3-small)
- **Optimize HNSW Parameters**: 
  - `M=16`: Good balance of accuracy and performance
  - `EF_CONSTRUCTION=200`: Higher values improve recall
  - `INITIAL_CAP=1000`: Set based on expected data size
- **Select Distance Metrics**: 
  - Cosine: Best for normalized embeddings (recommended for text)
  - L2: Euclidean distance for spatial relationships
  - IP: Inner product for recommendation systems
- **Handle Binary Data**: Use separate Redis clients for mixed text/binary operations
- **Implement TTL**: Use appropriate expiration times for different cache types
- **Error Handling**: Always include try/catch blocks for robust operations
- **Batch Operations**: Use pipelines for bulk indexing operations

## New Features & Advanced Examples

### 📊 Real Stock Market Analysis
- **`stock_timeseries_analyzer.py`**: Comprehensive financial analysis using real market data
- Features real-time stock data, technical indicators (RSI, moving averages), and trading signals
- Integrates with Yahoo Finance and Alpha Vantage APIs
- Stores time series data in Azure Managed Redis

### ⏱️ Time Series Testing Suite
- **`redis-timeseries-demo.py`**: Core RedisTimeSeries functionality
- **`redis-timeseries-test.py`**: Advanced time series testing scenarios
- **`run_timeseries_tests.py`**: Test orchestrator with multiple test suites
- **`TIMESERIES_TESTING_GUIDE.md`**: Comprehensive testing documentation
- Covers IoT sensors, financial data, performance monitoring, and real-world scenarios


### 🧪 Enhanced Testing & Validation
- **`test-pyodbc.py`**: Database connectivity testing
- **`test-gpt5.py`**: GPT-5 model integration testing
- Comprehensive error handling and validation
- Production-ready authentication patterns

## Getting Started - Updated

1. **Install all dependencies** (now includes time series and financial analysis packages):
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   - Copy `.env.template` to `.env`
   - Add your Azure Redis connection details
   - Optional: Add Alpha Vantage API key for real stock data

3. **Run comprehensive tests**:
   ```bash
   # Basic Redis operations and connection testing
   python redis-simple-test.py
   
   # Time series testing suite
   python run_timeseries_tests.py
   
   # Real stock market analysis
   python stock_timeseries_analyzer.py
   
   # Vector search demonstration
   python rediSearch-Index-vector-search.py
   ```

4. **Explore specific scenarios**:
   - E-commerce: `python redis-ecomm-catalog-shoppingcart.py`
   - LLM caching: `python redis-LLM-semantic-caching-cosine.py`
   - Pub/Sub messaging: `python redis-Publisher.py` and `python redis-Subscriber.py`

## Notes

This is a comprehensive collection of Redis implementations covering enterprise scenarios including:
- ✅ **Financial Analytics**: Real-time stock analysis with technical indicators
- ✅ **Time Series Analytics**: IoT, monitoring, and performance tracking
- ✅ **AI/ML Integration**: Vector search, semantic caching, and LLM optimization
- ✅ **Enterprise Patterns**: Pub/Sub, caching strategies, and SQL integration
- ✅ **Testing Frameworks**: Comprehensive validation and performance testing

Perfect for learning Redis capabilities and implementing production-ready solutions with Azure Managed Redis.