# ==============================================================================
# 🧠 Redis LLM Exact Caching Demo
# ==============================================================================
# Purpose: Demonstrate exact prompt caching for LLM responses using Redis
# - Identical prompts return cached responses (no API call)
# - Different prompts trigger new API calls and cache storage
# - Significant cost savings and performance improvement for repeated queries
# ==============================================================================

import os
import redis
from openai import AzureOpenAI
import hashlib
import json
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential

from dotenv import load_dotenv
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(override=True)

endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment = os.getenv("deployment")
subscription_key = os.getenv("AZURE_OPENAI_API_KEY")
model_name = os.getenv("model_name")
api_version = os.getenv("AZURE_OPENAI_API_VERSION")

client = AzureOpenAI(
    api_version=api_version,
    azure_endpoint=endpoint,
    api_key=subscription_key,
)

# Azure Cache for Redis setup
redis_host = os.getenv("AZURE_REDIS_HOST")
redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))

credential_provider = create_from_default_azure_credential(
         ("https://redis.azure.com/.default",),)

redis_client = redis.Redis(host=redis_host, 
                    port=redis_port, 
                    ssl=True, 
                    decode_responses=True, 
                    credential_provider=credential_provider,
                    socket_timeout=10,
                    socket_connect_timeout=10
                    )

# ---------- HELPER FUNCTIONS ----------

def normalize_message_content(content: str) -> str:
    """
    Normalize message content for flexible cache matching:
    - Convert to lowercase for case-insensitive matching
    - Remove question marks to ignore punctuation differences
    - Strip leading/trailing whitespace
    """
    normalized = content.lower().strip()
    # Remove question marks and other common punctuation variations
    normalized = normalized.replace('?', '').replace('!', '').replace('.', '')
    # Remove extra spaces
    normalized = ' '.join(normalized.split())
    return normalized

def make_cache_key(messages: list) -> str:
    """
    Create a deterministic hash key for a given chat messages list.
    Uses SHA-256 hash with normalized content for flexible matching.
    - Case insensitive
    - Ignores question marks and punctuation
    """
    # Create normalized version of messages for cache key
    normalized_messages = []
    for msg in messages:
        normalized_msg = {
            "role": msg["role"],
            "content": normalize_message_content(msg["content"])
        }
        normalized_messages.append(normalized_msg)
    
    encoded = json.dumps(normalized_messages, sort_keys=True).encode("utf-8")
    cache_key = "llmcache:" + hashlib.sha256(encoded).hexdigest()
    print(f"🔑 Generated cache key: {cache_key[:20]}...")
    
    # Show normalization for debugging
    for i, (original, normalized) in enumerate(zip(messages, normalized_messages)):
        if original["content"] != normalized["content"]:
            print(f"   📝 Normalized Message {i+1}: \"{original['content']}\" → \"{normalized['content']}\"")
    
    return cache_key

def get_cached_response(messages: list):
    print("\n🔍 Checking Redis cache for existing response...")
    key = make_cache_key(messages)
    cached = redis_client.get(key)
    if cached:
        print("✅ Cache hit! Returning cached response (no API call needed)")
        print("💰 Cost savings: ~$0.01-0.10 per request avoided")
        print("⚡ Performance: Instant response vs 1-3 seconds API call")
        return json.loads(cached)
    print("❌ Cache miss - will call OpenAI API and cache the response")
    return None

def set_cached_response(messages: list, response: dict, ttl=3600):
    print(f"💾 Storing response in Redis cache with TTL={ttl} seconds ({ttl//60} minutes)")
    key = make_cache_key(messages)
    redis_client.setex(key, ttl, json.dumps(response))
    print("✅ Response cached successfully for future identical requests")

# ---------- MAIN FUNCTION ----------
def chat_with_cache(messages: list):
    # First check cache
    cached = get_cached_response(messages)
    if cached:
        return cached

    # Otherwise call OpenAI API
    print(f"🌐 Making API call to Azure OpenAI...")
    print(f"📝 Model: {deployment}")
    print(f"📊 Max tokens: 16,384")
    response = client.chat.completions.create(
        model=deployment,
        messages=messages,
        max_completion_tokens=16384,
    )
    print("✅ API call completed successfully")

    # Store only what you need in cache
    result = {
        "content": response.choices[0].message.content,
        "id": response.id,
    }

    set_cached_response(messages, result)
    return result

def display_prompt_details(messages: list, query_number: int):
    """Display detailed information about the prompt being sent"""
    print(f"\n📋 QUERY #{query_number} DETAILS:")
    print("=" * 60)
    print("📝 Complete prompt structure:")
    for i, msg in enumerate(messages, 1):
        print(f"   Message {i} - {msg['role'].upper()}:")
        print(f"      Content: \"{msg['content']}\"")
        print(f"      Length: {len(msg['content'])} characters")
    
    # Show the exact JSON that will be hashed
    prompt_json = json.dumps(messages, sort_keys=True)
    print(f"\n🔍 JSON representation for hashing:")
    print(f"   {prompt_json}")
    print(f"   Total JSON length: {len(prompt_json)} characters")

def display_response_details(response: dict, query_number: int, is_cached: bool):
    """Display detailed information about the response received"""
    print(f"\n📤 QUERY #{query_number} RESPONSE:")
    print("=" * 60)
    
    if is_cached:
        print("🎯 Source: Redis Cache (no API cost)")
        print("⚡ Speed: Instant retrieval")
    else:
        print("🌐 Source: OpenAI API (billable request)")
        print("💰 Cost: ~$0.01-0.10 per request")
    
    print(f"📄 Response ID: {response.get('id', 'N/A')}")
    print(f"📊 Content length: {len(response['content'])} characters")
    print(f"📝 Full response:")
    print("-" * 40)
    print(response['content'])
    print("-" * 40)

def run_interactive_demo():
    """Run interactive LLM caching demo"""
    print("\n" + "="*80)
    print("🧪 INTERACTIVE LLM EXACT CACHING DEMO")
    print("="*80)
    print("💡 Instructions:")
    print("• Type your questions and see caching in action")
    print("• Identical questions will be served from cache")
    print("• Type 'quit', 'exit', or 'q' to stop")
    print("• Type 'demo' to run predefined test scenarios")
    print("="*80)
    
    query_count = 0
    conversation_history = []
    
    while True:
        print(f"\n{'='*20} NEW QUERY {'='*20}")
        user_input = input("\n💬 Enter your question: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("\n👋 Goodbye! Thanks for testing LLM caching!")
            break
            
        if user_input.lower() == 'demo':
            run_predefined_demo()
            continue
            
        if not user_input:
            print("⚠️ Please enter a question or 'quit' to exit.")
            continue
        
        query_count += 1
        
        # Create messages for this query
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_input}
        ]
        
        # Display detailed prompt information
        display_prompt_details(messages, query_count)
        
        # Check if this exact prompt exists in Redis cache AND session history
        print(f"\n🔍 Checking both Redis cache and session history (with flexible matching)...")
        
        # Normalize current query for comparison
        normalized_current = normalize_message_content(user_input)
        
        # Check session history with normalized comparison
        previous_queries = [item['prompt'] for item in conversation_history]
        normalized_previous = [normalize_message_content(query) for query in previous_queries]
        in_session_history = normalized_current in normalized_previous
        
        # Check if it exists in Redis cache using the new cache key generation
        cache_key = make_cache_key(messages)
        in_redis_cache = redis_client.exists(cache_key)
        
        if in_session_history and in_redis_cache:
            # Find the original query that matches (for display purposes)
            matched_index = normalized_previous.index(normalized_current)
            prev_index = matched_index + 1
            original_query = previous_queries[matched_index]
            print(f"📋 Similar question asked in this session (Query #{prev_index}: \"{original_query}\") AND exists in Redis cache")
            print("🎯 Expecting cache hit from Redis...")
        elif in_redis_cache:
            print(f"💾 Similar question exists in Redis cache from a previous session")
            print("🎯 Expecting cache hit from Redis...")
        elif in_session_history:
            matched_index = normalized_previous.index(normalized_current)
            prev_index = matched_index + 1
            original_query = previous_queries[matched_index]
            print(f"📋 Similar question asked in this session (Query #{prev_index}: \"{original_query}\") but Redis cache may have expired")
            print("🤔 Cache hit/miss depends on TTL expiration...")
        else:
            print("🆕 This is a completely new question (not in session history or Redis cache)")
            print("🎯 Expecting cache miss...")
        
        # Make the request
        import time
        start_time = time.time()
        
        # Check if it will be cached BEFORE making the call
        temp_cached = get_cached_response(messages)
        will_be_cached = temp_cached is not None
        
        if will_be_cached:
            response = temp_cached
            print("🚀 Retrieved from cache (skipping duplicate cache check)")
        else:
            response = chat_with_cache(messages)
        
        end_time = time.time()
        
        # Use actual cache status instead of timing
        was_cached = will_be_cached
        
        # Display detailed response information
        display_response_details(response, query_count, was_cached)
        
        print(f"\n⏱️ Response time: {end_time - start_time:.4f} seconds")
        
        # Add to conversation history
        conversation_history.append({
            'query_num': query_count,
            'prompt': user_input,
            'response': response['content'][:100] + "..." if len(response['content']) > 100 else response['content'],
            'was_cached': was_cached,
            'timestamp': time.time()
        })
        
        # Show conversation summary
        print(f"\n📊 SESSION SUMMARY:")
        print(f"   Total queries: {query_count}")
        cached_count = sum(1 for item in conversation_history if item['was_cached'])
        print(f"   Cache hits: {cached_count}")
        print(f"   Cache misses: {query_count - cached_count}")
        print(f"   Cache hit rate: {(cached_count / query_count * 100):.1f}%")

def run_predefined_demo():
    """Run predefined test scenarios"""
    print("\n" + "="*80)
    print("🔬 PREDEFINED TEST SCENARIOS - FLEXIBLE CACHE MATCHING")
    print("="*80)
    print("💡 This demo shows flexible cache matching:")
    print("   • Case insensitive: 'What is...' matches 'what is...'")
    print("   • Punctuation ignored: 'France?' matches 'France'")
    print("   • Combined: 'Machine Learning!' matches 'machine learning'")
    print("="*80)
    
    test_queries = [
        "What is the capital of France?",
        "Tell me about machine learning",
        "what is the capital of france",  # Same question, different case - should hit cache
        "How does Redis work?",
        "Tell me about machine learning!",  # Same question with punctuation - should hit cache
        "what is the capital of france?",  # Same question, different case + punctuation - should hit cache
        "How does redis work",  # Same question, different case, no punctuation - should hit cache
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n🔬 PREDEFINED TEST {i}")
        print("-" * 50)
        
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": query}
        ]
        
        display_prompt_details(messages, i)
        
        import time
        start_time = time.time()
        response = chat_with_cache(messages)
        end_time = time.time()
        
        was_cached = end_time - start_time < 0.1
        display_response_details(response, i, was_cached)
        
        print(f"⏱️ Response time: {end_time - start_time:.4f} seconds")
        
        if i < len(test_queries):
            input("\n⏸️ Press Enter to continue to next test...")

# ---------- MAIN ENTRY POINT ----------
if __name__ == "__main__":
    print("\n" + "="*80)
    print("🚀 REDIS LLM EXACT CACHING - INTERACTIVE MODE")
    print("="*80)
    
    choice = input("\nChoose mode:\n1. Interactive queries\n2. Predefined demo\n3. Both\n\nEnter choice (1/2/3): ").strip()
    
    if choice == "1":
        run_interactive_demo()
    elif choice == "2":
        run_predefined_demo()
    elif choice == "3":
        run_predefined_demo()
        input("\n🔄 Press Enter to start interactive mode...")
        run_interactive_demo()
    else:
        print("Invalid choice. Starting interactive mode...")
        run_interactive_demo()