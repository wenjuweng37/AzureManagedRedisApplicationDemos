import os
import redis
from openai import AzureOpenAI
import hashlib
import json
import numpy as np
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential

from dotenv import load_dotenv
from redis.commands.search.field import VectorField, TextField
from redis.commands.search.index_definition import IndexDefinition, IndexType
from redis.commands.search.query import Query

os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(override=True)

# ---------- Azure OpenAI Setup ----------
client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
)

deployment = os.getenv("deployment")  # chat model
embedding_deployment = os.getenv("embedding_deployment")  # e.g. "text-embedding-3-small"

# ---------- Azure Redis Setup ----------
redis_host = os.getenv("AZURE_REDIS_HOST")
redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))
credential_provider = create_from_default_azure_credential(
    ("https://redis.azure.com/.default",),
)   
redis_client = redis.Redis(
    host=redis_host,
    port=redis_port,
    ssl=True,
    decode_responses=True,
    credential_provider=credential_provider,
)

print("📋 Available Redis Modules:")
modules = redis_client.module_list()
for module in modules:
    print(f"  - {module}")

DIM = 1536  # depends on your embedding model (text-embedding-3-small = 1536)

def create_index():
    """Create a vector search index for LLM cache"""
    try:
        redis_client.ft("llm_cache").info()  # check if exists
        print("✅ Index 'llm_cache' already exists")
        return True
    except:
        print("🔨 Creating new index 'llm_cache'...")
        schema = (
            TextField("query", weight=2.0),  # Original query text
            TextField("response"),  # LLM response
            TextField("model"),  # Model used
            TextField("timestamp"),  # When cached
            VectorField("embedding",
                        "HNSW",
                        {
                            "TYPE": "FLOAT32",
                            "DIM": DIM,
                            "DISTANCE_METRIC": "COSINE",
                            "INITIAL_CAP": 1000,
                            "M": 16,  # Number of connections for each node
                            "EF_CONSTRUCTION": 200,  # Size of dynamic candidate list
                        }
            ),
        )
        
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

def get_embedding(text):
    """Generate embedding for text using Azure OpenAI"""
    try:
        response = client.embeddings.create(
            input=text,
            model=embedding_deployment
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"❌ Error generating embedding: {e}")
        return None

def cache_llm_response(query, response, model_name=None, ttl_seconds=None):
    """Cache an LLM response with its vector embedding"""
    # Generate embedding for the query
    embedding = get_embedding(query)
    if embedding is None:
        return False
    
    # Create unique key
    query_hash = hashlib.md5(query.encode()).hexdigest()[:10]
    key = f"llmcache:{query_hash}"
    
    # Store in Redis hash using binary client for embedding data
    try:
        # Use a separate Redis client without decode_responses for binary data
        binary_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            ssl=True,
            decode_responses=False,  # Keep binary data as bytes
            credential_provider=credential_provider,
        )
        
        # Store text fields with main client and binary data with binary client
        text_fields = {
            "query": query,
            "response": response,
            "model": model_name or deployment,
            "timestamp": str(int(os.times().elapsed * 1000)),  # milliseconds
        }
        
        # Store text fields
        redis_client.hset(key, mapping=text_fields)
        
        # Store binary embedding separately
        binary_client.hset(
            key.encode('utf-8'),
            b"embedding",
            np.array(embedding, dtype=np.float32).tobytes()
        )
        
        # Set TTL if specified
        if ttl_seconds:
            redis_client.expire(key, ttl_seconds)
            print(f"✅ Cached response for query: '{query[:50]}...' (TTL: {ttl_seconds}s)")
        else:
            print(f"✅ Cached response for query: '{query[:50]}...' (permanent)")
        
        return key
    except Exception as e:
        print(f"❌ Error caching response: {e}")
        return None

def search_similar_queries(query, top_k=5, similarity_threshold=0.8):
    """Search for similar cached queries using vector similarity"""
    # Generate embedding for search query
    query_embedding = get_embedding(query)
    if query_embedding is None:
        return []
    
    try:
        # Create Redis client without decode_responses for vector search
        search_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            ssl=True,
            decode_responses=False,  # Keep binary data as bytes for search
            credential_provider=credential_provider,
        )
        
        # Create vector search query
        vector_query = Query(
            f"*=>[KNN {top_k} @embedding $vector AS score]"
        ).sort_by("score").paging(0, top_k).return_fields(
            "query", "response", "model", "timestamp", "score"
        ).dialect(2)
        
        # Execute search
        results = search_client.ft("llm_cache").search(
            vector_query,
            query_params={
                "vector": np.array(query_embedding, dtype=np.float32).tobytes()
            }
        )
        
        # Filter by similarity threshold and format results
        similar_queries = []
        for doc in results.docs:
            similarity = 1 - float(doc.score)  # Convert distance to similarity
            if similarity >= similarity_threshold:
                # Decode the text fields from bytes to strings
                query_text = doc.query.decode('utf-8') if isinstance(doc.query, bytes) else doc.query
                response_text = doc.response.decode('utf-8') if isinstance(doc.response, bytes) else doc.response
                model_text = doc.model.decode('utf-8') if isinstance(doc.model, bytes) else doc.model
                timestamp_text = doc.timestamp.decode('utf-8') if isinstance(doc.timestamp, bytes) else doc.timestamp
                
                similar_queries.append({
                    "query": query_text,
                    "response": response_text,
                    "model": model_text,
                    "timestamp": timestamp_text,
                    "similarity": round(similarity, 4)
                })
        
        return similar_queries
        
    except Exception as e:
        print(f"❌ Error searching similar queries: {e}")
        return []

def get_cached_response(query, similarity_threshold=0.85):
    """Get cached response if similar query exists"""
    similar = search_similar_queries(query, top_k=1, similarity_threshold=similarity_threshold)
    
    if similar:
        best_match = similar[0]
        print(f"🎯 Found similar cached query (similarity: {best_match['similarity']})")
        print(f"   Original: {best_match['query']}")
        print(f"   Current:  {query}")
        return best_match['response']
    
    return None

def list_cached_entries(limit=10):
    """List recent cached entries"""
    try:
        keys = redis_client.keys("llmcache:*")
        print(f"📋 Found {len(keys)} cached entries:")
        
        for i, key in enumerate(keys[:limit]):
            # Check the data type of the key first
            key_type = redis_client.type(key)
            
            if key_type == 'hash':
                # Handle hash-type keys (current format)
                # Use a separate Redis client without decode_responses for binary data
                binary_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    ssl=True,
                    decode_responses=False,  # Keep binary data as bytes
                    credential_provider=credential_provider,
                )
                
                # Get the entry with binary client
                # Convert key to bytes if it's a string (since binary client expects bytes)
                key_bytes = key.encode('utf-8') if isinstance(key, str) else key
                entry_binary = binary_client.hgetall(key_bytes)
                
                if entry_binary:
                    # Manually decode text fields, skip binary embedding field
                    entry = {}
                    for field, value in entry_binary.items():
                        field_name = field.decode('utf-8') if isinstance(field, bytes) else field
                        
                        # Skip the embedding field (binary data)
                        if field_name == 'embedding':
                            entry[field_name] = f"<binary vector data: {len(value)} bytes>"
                        else:
                            # Decode text fields
                            entry[field_name] = value.decode('utf-8') if isinstance(value, bytes) else value
                    
                    print(f"\n{i+1}. Key: {key} (hash)")
                    print(f"   Query: {entry.get('query', 'N/A')[:80]}...")
                    print(f"   Response: {entry.get('response', 'N/A')[:100]}...")
                    print(f"   Model: {entry.get('model', 'N/A')}")
                    print(f"   Timestamp: {entry.get('timestamp', 'N/A')}")
                    print(f"   Embedding: {entry.get('embedding', 'N/A')}")
                    
            elif key_type == 'string':
                # Handle string-type keys (legacy format)
                try:
                    # Try to parse as JSON
                    value = redis_client.get(key)
                    if value:
                        import json
                        try:
                            entry = json.loads(value)
                            print(f"\n{i+1}. Key: {key} (string)")
                            print(f"   Query: {entry.get('query', 'N/A')[:80]}...")
                            print(f"   Response: {entry.get('response', 'N/A')[:100]}...")
                            print(f"   Model: {entry.get('model', 'N/A')}")
                            print(f"   Timestamp: {entry.get('timestamp', 'N/A')}")
                            print(f"   Embedding: {'<embedded data>' if 'embedding' in entry else 'N/A'}")
                        except json.JSONDecodeError:
                            print(f"\n{i+1}. Key: {key} (string - raw)")
                            print(f"   Raw Value: {value[:200]}...")
                except Exception as e:
                    print(f"\n{i+1}. Key: {key} (string - error)")
                    print(f"   Error reading: {e}")
            else:
                print(f"\n{i+1}. Key: {key} (type: {key_type})")
                print(f"   Unsupported key type: {key_type}")
                
    except Exception as e:
        print(f"❌ Error listing entries: {e}")

def cleanup_old_cache_entries():
    """Clean up old string-type cache entries that don't work with vector search"""
    try:
        keys = redis_client.keys("llmcache:*")
        string_keys = []
        
        for key in keys:
            key_type = redis_client.type(key)
            if key_type == 'string':
                string_keys.append(key)
        
        if string_keys:
            print(f"🧹 Found {len(string_keys)} old string-type cache entries that need cleanup.")
            cleanup = input("Would you like to remove these incompatible entries? (y/n): ").strip().lower()
            
            if cleanup == 'y':
                for key in string_keys:
                    redis_client.delete(key)
                print(f"✅ Removed {len(string_keys)} old cache entries.")
                return True
            else:
                print("⚠️ Warning: String-type entries won't work with vector search.")
                
        return False
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")
        return False

def demo_vector_search():
    """Interactive demonstration of the vector search functionality"""
    print("\n🚀 Interactive Redis Vector Search Demo")
    print("=" * 50)
    
    # Create index
    if not create_index():
        print("❌ Failed to create index. Exiting demo.")
        return
    
    # Check for and optionally clean up old cache entries
    cleanup_old_cache_entries()
    
    # Sample queries and responses for demonstration
    sample_data = [
        ("What is machine learning?", "Machine learning is a subset of artificial intelligence that enables computers to learn and make decisions from data without being explicitly programmed."),
        ("Explain artificial intelligence", "Artificial intelligence (AI) refers to the simulation of human intelligence in machines that are programmed to think and learn like humans."),
        ("How does deep learning work?", "Deep learning is a subset of machine learning that uses neural networks with multiple layers to model and understand complex patterns in data."),
        ("What is natural language processing?", "Natural language processing (NLP) is a branch of AI that helps computers understand, interpret, and manipulate human language."),
        ("What is Redis?", "Redis is an open-source, in-memory data structure store used as a database, cache, and message broker."),
        ("How to use Azure OpenAI?", "Azure OpenAI provides REST API access to OpenAI's language models including GPT-4, GPT-3.5-turbo, and embedding models."),
        ("What is vector similarity search?", "Vector similarity search finds items that are semantically similar by comparing their vector representations in high-dimensional space."),
        ("Explain semantic caching", "Semantic caching stores and retrieves data based on the meaning of queries rather than exact string matches, improving cache hit rates."),
    ]
    
    # Check if we need to populate with sample data
    existing_keys = redis_client.keys("llmcache:*")
    if len(existing_keys) == 0:
        print("\n📝 No existing cache found. Populating with sample data...")
        for query, response in sample_data:
            cache_llm_response(query, response)
        print(f"✅ Added {len(sample_data)} sample entries to cache")
    else:
        print(f"\n📋 Found {len(existing_keys)} existing cached entries")
    
    print("\n" + "=" * 60)
    print("🎯 INTERACTIVE VECTOR SEARCH")
    print("=" * 60)
    print("Enter your queries to search for similar cached responses.")
    print("Commands:")
    print("  - Type a query to search for similar entries")
    print("  - 'list' - Show all cached entries") 
    print("  - 'cache <query>' - Cache a new query (will prompt for response and TTL)")
    print("  - 'clear' - Clear the screen")
    print("  - 'quit' or 'exit' - Exit the demo")
    print("  - 'help' - Show this help message")
    print("-" * 60)
    
    while True:
        try:
            user_input = input("\n🔍 Enter your query (or command): ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye! Thank you for trying the Redis Vector Search demo.")
                break
            
            elif user_input.lower() == 'help':
                print("\nAvailable commands:")
                print("  - Type a query to search for similar entries")
                print("  - 'list' - Show all cached entries")
                print("  - 'cache <query>' - Cache a new query (with optional TTL)")
                print("  - 'clear' - Clear the screen")
                print("  - 'quit'/'exit' - Exit the demo")
                continue
            
            elif user_input.lower() == 'list':
                list_cached_entries(20)
                continue
            
            elif user_input.lower() == 'clear':
                os.system('cls' if os.name == 'nt' else 'clear')
                print("🚀 Interactive Redis Vector Search Demo")
                print("=" * 50)
                continue
            
            elif user_input.lower().startswith('cache '):
                query_to_cache = user_input[6:].strip()  # Remove 'cache ' prefix
                if query_to_cache:
                    response = input(f"📝 Enter response for '{query_to_cache}': ").strip()
                    if response:
                        # Ask for TTL
                        ttl_input = input("⏰ Enter TTL in seconds (press Enter for permanent): ").strip()
                        ttl_seconds = None
                        if ttl_input:
                            try:
                                ttl_seconds = int(ttl_input)
                                if ttl_seconds <= 0:
                                    print("⚠️ TTL must be positive, using permanent storage")
                                    ttl_seconds = None
                            except ValueError:
                                print("⚠️ Invalid TTL, using permanent storage")
                                ttl_seconds = None
                        
                        result = cache_llm_response(query_to_cache, response, ttl_seconds=ttl_seconds)
                        if result:
                            print(f"✅ Successfully cached: {result}")
                        else:
                            print("❌ Failed to cache the entry")
                    else:
                        print("❌ Response cannot be empty")
                else:
                    print("❌ Please provide a query to cache. Usage: cache <your query>")
                continue
            
            # Regular search query
            print(f"\n🔎 Searching for: '{user_input}'")
            print("-" * 40)
            
            # First, check for high-confidence cached response
            cached_response = get_cached_response(user_input, similarity_threshold=0.85)
            if cached_response:
                print(f"💡 CACHED RESPONSE:")
                print(f"   {cached_response}")
                print("\n" + "="*40)
            
            # Show similarity search results
            similar = search_similar_queries(user_input, top_k=5, similarity_threshold=0.5)
            
            if similar:
                print(f"\n📊 Found {len(similar)} similar queries:")
                for i, match in enumerate(similar, 1):
                    similarity_percent = match['similarity'] * 100
                    print(f"\n{i}. Similarity: {similarity_percent:.1f}%")
                    print(f"   Query: {match['query']}")
                    print(f"   Response: {match['response'][:150]}{'...' if len(match['response']) > 150 else ''}")
                    print(f"   Model: {match['model']} | Time: {match['timestamp']}")
                    
                    # Offer to show full response for high similarity matches
                    if match['similarity'] > 0.8:
                        show_full = input(f"   📖 Show full response? (y/n): ").strip().lower()
                        if show_full == 'y':
                            print(f"   Full Response: {match['response']}")
            else:
                print("❌ No similar queries found above the similarity threshold.")
                
                # Offer to cache this as a new entry
                cache_new = input("💾 Would you like to cache this query? (y/n): ").strip().lower()
                if cache_new == 'y':
                    response = input("📝 Enter the response: ").strip()
                    if response:
                        # Ask for TTL
                        ttl_input = input("⏰ Enter TTL in seconds (press Enter for permanent): ").strip()
                        ttl_seconds = None
                        if ttl_input:
                            try:
                                ttl_seconds = int(ttl_input)
                                if ttl_seconds <= 0:
                                    print("⚠️ TTL must be positive, using permanent storage")
                                    ttl_seconds = None
                            except ValueError:
                                print("⚠️ Invalid TTL, using permanent storage")
                                ttl_seconds = None
                        
                        result = cache_llm_response(user_input, response, ttl_seconds=ttl_seconds)
                        if result:
                            print(f"✅ Successfully cached: {result}")
                        else:
                            print("❌ Failed to cache the entry")
                    else:
                        print("❌ Response cannot be empty")
            
        except KeyboardInterrupt:
            print("\n\n👋 Demo interrupted. Goodbye!")
            break
        except EOFError:
            print("\n\n👋 Demo ended. Goodbye!")
            break
        except Exception as e:
            print(f"❌ An error occurred: {e}")
            continue

if __name__ == "__main__":
    demo_vector_search()