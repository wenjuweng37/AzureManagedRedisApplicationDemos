import os
import redis
import json
import hashlib
import numpy as np
import time
from openai import AzureOpenAI

from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv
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

print(f"🔌 Connecting to Azure Managed Redis: {redis_host}:{redis_port}")
print("🔐 Using Azure Entra ID authentication...")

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

# Test connection
try:
    redis_client.ping()
    print("✅ Redis connection successful")
except Exception as e:
    print(f"❌ Redis connection failed: {e}")
    exit(1)

# ---------- Helper Functions ----------

def cosine_similarity(vec1, vec2):
    """Calculate cosine similarity between two vectors"""
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))

def embed_text(text: str):
    """Generate embedding for given text using Azure OpenAI"""
    print(f"🧠 Generating embedding for: \"{text[:50]}{'...' if len(text) > 50 else ''}\"")
    response = client.embeddings.create(
        model=embedding_deployment,
        input=text
    )
    embedding = response.data[0].embedding
    print(f"✅ Generated {len(embedding)}-dimensional embedding")
    return embedding

def find_semantic_cache(user_prompt: str, threshold=0.8):
    """Look for semantically similar cached responses with detailed logging"""
    print(f"\n🔍 Searching for semantically similar cached responses...")
    print(f"📊 Similarity threshold: {threshold:.2f}")
    
    new_vec = embed_text(user_prompt)
    best_match = None
    best_similarity = 0
    
    # Count total cache entries
    cache_keys = list(redis_client.scan_iter("llmsemantic:*:embedding"))
    print(f"📋 Checking {len(cache_keys)} cached embeddings...")
    
    if not cache_keys:
        print("💾 No semantic cache entries found")
        return None, 0

    # Check each cached embedding
    for i, key in enumerate(cache_keys, 1):
        try:
            cached_vec = json.loads(redis_client.get(key))
            sim = cosine_similarity(new_vec, cached_vec)
            
            # Show top similarities even if below threshold
            if sim > best_similarity:
                best_similarity = sim
                best_match = key
            
            print(f"   {i:2d}. Similarity: {sim:.3f} - {key.split(':')[1][:20]}...")
            
            if sim >= threshold:
                # Found a semantically close match
                base_key = key.replace(":embedding", "")
                cached_response = redis_client.get(base_key + ":response")
                if cached_response:
                    print(f"🎯 SEMANTIC CACHE HIT! (similarity={sim:.3f})")
                    print(f"💾 Using cached response from similar query")
                    print("⚡ Performance: Instant response vs 1-3 seconds API call + embedding generation")
                    return json.loads(cached_response), sim
        except Exception as e:
            print(f"⚠️ Error processing cache key {key}: {e}")
            continue
    
    print(f"❌ No semantic match found above threshold {threshold:.2f}")
    print(f"🏆 Best match: {best_similarity:.3f} (below threshold)")
    return None, best_similarity

def set_semantic_cache(user_prompt: str, response: dict, ttl=3600):
    """Store response and embedding in semantic cache with detailed logging"""
    print(f"💾 Storing response in semantic cache with TTL={ttl} seconds ({ttl//60} minutes)")
    vec = embed_text(user_prompt)
    
    # Use consistent key format with other cache scripts
    prompt_hash = hashlib.sha256(user_prompt.encode("utf-8")).hexdigest()[:12]
    base_key = f"llmsemantic:{prompt_hash}"
    
    redis_client.setex(base_key + ":embedding", ttl, json.dumps(vec))
    redis_client.setex(base_key + ":response", ttl, json.dumps(response))
    redis_client.setex(base_key + ":prompt", ttl, user_prompt)  # Store original prompt for reference
    
    print(f"✅ Cached response and {len(vec)}-D embedding for future semantic matching")
    print(f"🔑 Cache keys: {base_key}:*")

def chat_with_semantic_cache(messages: list, threshold=0.8):
    """Chat with semantic caching - enhanced with detailed logging"""
    # Get the last user message
    last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    
    print(f"📝 User query: \"{last_user_msg}\"")
    print(f"🔍 Searching semantic cache with threshold: {threshold:.2f}")

    # First try semantic cache
    cached, similarity = find_semantic_cache(last_user_msg, threshold)
    if cached:
        cached["similarity"] = similarity  # Add similarity score to response
        return cached, True

    # Otherwise call Azure OpenAI
    print(f"🌐 Making API call to Azure OpenAI...")
    print(f"📝 Model: {deployment}")
    print(f"📊 Max tokens: 16,384")
    
    response = client.chat.completions.create(
        model=deployment,
        messages=messages,
        max_completion_tokens=16384,
    )
    
    print("✅ API call completed successfully")

    result = {
        "content": response.choices[0].message.content,
        "id": response.id,
        "model": deployment,
        "timestamp": int(time.time())
    }

    set_semantic_cache(last_user_msg, result)
    return result, False

def display_prompt_details(messages: list, query_number: int):
    """Display detailed information about the prompt being sent"""
    print(f"\n📋 QUERY #{query_number} DETAILS:")
    print("=" * 60)
    print("📝 Complete prompt structure:")
    for i, msg in enumerate(messages, 1):
        print(f"   Message {i} - {msg['role'].upper()}:")
        print(f"      Content: \"{msg['content']}\"")
        print(f"      Length: {len(msg['content'])} characters")
    
    user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    print(f"\n🧠 Will generate embedding for: \"{user_msg}\"")
    print(f"📏 Query length: {len(user_msg)} characters")

def display_response_details(response: dict, query_number: int, was_cached: bool, similarity: float = None):
    """Display detailed information about the response received"""
    print(f"\n📤 QUERY #{query_number} RESPONSE:")
    print("=" * 60)
    
    if was_cached:
        print("🎯 Source: Redis Semantic Cache (no API cost)")
        print("⚡ Speed: Instant retrieval")
        if similarity:
            print(f"📊 Semantic similarity: {similarity:.3f}")
    else:
        print("🌐 Source: OpenAI API (billable request + embedding generation)")
        print("💰 Cost: ~$0.01-0.10 per request + ~$0.001 for embedding")
    
    print(f"📄 Response ID: {response.get('id', 'N/A')}")
    print(f"🤖 Model: {response.get('model', deployment)}")
    print(f"📊 Content length: {len(response['content'])} characters")
    print(f"📝 Full response:")
    print("-" * 40)
    print(response['content'])
    print("-" * 40)

def run_interactive_demo():
    """Run interactive LLM semantic caching demo"""
    print("\n" + "="*80)
    print("🧪 INTERACTIVE LLM SEMANTIC CACHING DEMO")
    print("="*80)
    print("💡 Instructions:")
    print("• Type your questions and see semantic caching in action")
    print("• Similar questions will be served from cache (even if worded differently)")
    print("• Type 'quit', 'exit', or 'q' to stop")
    print("• Type 'demo' to run predefined test scenarios")
    print("• Type 'threshold X' to change similarity threshold (e.g., 'threshold 0.85')")
    print("="*80)
    
    query_count = 0
    conversation_history = []
    current_threshold = 0.8
    
    while True:
        print(f"\n{'='*20} NEW QUERY {'='*20}")
        print(f"Current similarity threshold: {current_threshold:.2f}")
        user_input = input("\n💬 Enter your question: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("\n👋 Goodbye! Thanks for testing semantic LLM caching!")
            break
            
        if user_input.lower() == 'demo':
            run_predefined_demo()
            continue
            
        if user_input.lower().startswith('threshold '):
            try:
                new_threshold = float(user_input.split()[1])
                if 0.1 <= new_threshold <= 1.0:
                    current_threshold = new_threshold
                    print(f"✅ Similarity threshold updated to {current_threshold:.2f}")
                else:
                    print("⚠️ Threshold must be between 0.1 and 1.0")
            except (IndexError, ValueError):
                print("⚠️ Invalid format. Use: threshold 0.85")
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
        
        # Make the request with timing
        start_time = time.time()
        response, was_cached = chat_with_semantic_cache(messages, current_threshold)
        end_time = time.time()
        
        # Display detailed response information
        similarity = response.get("similarity", None)
        display_response_details(response, query_count, was_cached, similarity)
        
        print(f"\n⏱️ Response time: {end_time - start_time:.4f} seconds")
        
        # Add to conversation history
        conversation_history.append({
            'query_num': query_count,
            'prompt': user_input,
            'response': response['content'][:100] + "..." if len(response['content']) > 100 else response['content'],
            'was_cached': was_cached,
            'similarity': similarity,
            'timestamp': time.time()
        })
        
        # Show conversation summary
        print(f"\n📊 SESSION SUMMARY:")
        print(f"   Total queries: {query_count}")
        cached_count = sum(1 for item in conversation_history if item['was_cached'])
        print(f"   Cache hits: {cached_count}")
        print(f"   Cache misses: {query_count - cached_count}")
        print(f"   Cache hit rate: {(cached_count / query_count * 100):.1f}%")
        if cached_count > 0:
            avg_similarity = sum(item['similarity'] for item in conversation_history if item['was_cached'] and item['similarity']) / cached_count
            print(f"   Average similarity: {avg_similarity:.3f}")

def run_predefined_demo():
    """Run predefined test scenarios for semantic caching"""
    print("\n" + "="*80)
    print("🔬 PREDEFINED SEMANTIC CACHING TEST SCENARIOS")
    print("="*80)
    print("💡 This demo shows semantic caching with similar but differently worded queries:")
    print("   • 'What is AI?' vs 'Tell me about artificial intelligence'")
    print("   • 'How does Redis work?' vs 'Explain Redis functionality'")
    print("   • 'Paris travel tips' vs 'What to see in Paris'")
    print("="*80)
    
    test_queries = [
        "What is artificial intelligence?",
        "How does Redis work?",
        "What are the best places to visit in Paris?",
        "Tell me about AI and machine learning",  # Similar to query 1 - should hit cache
        "Explain how Redis functions",  # Similar to query 2 - should hit cache
        "I'm traveling to Paris, what should I see?",  # Similar to query 3 - should hit cache
        "What is machine learning?",  # Related to AI but more specific
        "How fast is Redis?",  # Related to Redis but different aspect
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n🔬 PREDEFINED TEST {i}")
        print("-" * 50)
        
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": query}
        ]
        
        display_prompt_details(messages, i)
        
        start_time = time.time()
        response, was_cached = chat_with_semantic_cache(messages, threshold=0.8)
        end_time = time.time()
        
        similarity = response.get("similarity", None)
        display_response_details(response, i, was_cached, similarity)
        
        print(f"⏱️ Response time: {end_time - start_time:.4f} seconds")
        
        if i < len(test_queries):
            input("\n⏸️ Press Enter to continue to next test...")

# ---------- MAIN ENTRY POINT ----------
if __name__ == "__main__":
    print("\n" + "="*80)
    print("🚀 REDIS LLM SEMANTIC CACHING - INTERACTIVE MODE")
    print("="*80)
    print("🧠 Using cosine similarity for semantic matching")
    print(f"🤖 Chat model: {deployment}")
    print(f"🧮 Embedding model: {embedding_deployment}")
    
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
