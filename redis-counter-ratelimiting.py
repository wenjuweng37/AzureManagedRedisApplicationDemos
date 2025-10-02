#!/usr/bin/env python3
"""
Redis Counter & Rate Limiting Demo
=================================

Simple demonstration of Redis counters and rate limiting patterns including:
- Website visit counters and analytics
- API rate limiting (requests per minute/hour)
- User action tracking and throttling
- Real-time dashboard counters
- Sliding window rate limiting

Use Cases Demonstrated:
1. Website Analytics: Page views, unique visitors, button clicks
2. API Protection: Prevent abuse with configurable rate limits
3. User Throttling: Limit user actions (posts, downloads, messages)
4. System Monitoring: Track errors, warnings, system events

Features:
- Multiple rate limiting algorithms (fixed window, sliding window)
- Interactive counter management
- Real-time rate limit testing
- Performance monitoring and statistics
- Easy-to-understand Redis patterns

"""

import redis
import json
import time
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import os
from dotenv import load_dotenv
from redis_entraid.cred_provider import create_from_default_azure_credential

# Load environment variables
load_dotenv()

class RedisCounterRateLimitDemo:
    def __init__(self):
        """Initialize Redis connection and rate limiting configurations"""
        try:
            # Redis connection setup
            redis_host = os.getenv("AZURE_REDIS_HOST", "localhost")
            redis_port = int(os.getenv("AZURE_REDIS_PORT", "6379"))
            
            print("🔢 Redis Counter & Rate Limiting Demo")
            print("=" * 45)
            
            print("🔗 Connecting to Azure Managed Redis...")
            print(f"   Host: {redis_host}")
            print(f"   Port: {redis_port}")
            
            if redis_host != 'localhost':
                # Use Azure Entra ID authentication for Azure Managed Redis
                credential_provider = create_from_default_azure_credential(
                    ("https://redis.azure.com/.default",),)
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    ssl=True,
                    credential_provider=credential_provider,
                    decode_responses=True,
                    socket_timeout=10,
                    socket_connect_timeout=10
                )
            else:
                # Local Redis connection
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    decode_responses=True
                )
            
            # Test connection
            self.redis_client.ping()
            print("✅ Connected to Redis successfully!")
            
            # Rate limit configurations
            self.rate_limits = {
                'api_requests': {'limit': 10, 'window': 60, 'description': 'API requests per minute'},
                'user_posts': {'limit': 5, 'window': 300, 'description': 'User posts per 5 minutes'},
                'downloads': {'limit': 3, 'window': 3600, 'description': 'File downloads per hour'},
                'login_attempts': {'limit': 5, 'window': 900, 'description': 'Login attempts per 15 minutes'}
            }
            
            # Demo statistics
            self.stats = {
                'counters_created': 0,
                'rate_limit_checks': 0,
                'blocked_requests': 0,
                'allowed_requests': 0
            }
            
        except Exception as e:
            print(f"❌ Redis connection failed: {e}")
            print("💡 Please check your .env file and Redis configuration")
            raise

    def simple_counter_demo(self):
        """Demonstrate basic Redis counters"""
        print("\n🔢 Simple Counter Demo")
        print("=" * 40)
        
        # Website analytics counters
        counters = {
            'website:page_views': 'Total page views',
            'website:unique_visitors': 'Unique visitors today',
            'website:button_clicks': 'Button clicks',
            'api:total_requests': 'Total API requests',
            'errors:404_count': '404 errors',
            'downloads:total': 'File downloads'
        }
        
        print("📊 Simulating website activity...")
        
        # Simulate some activity
        for i in range(50):
            # Random page views
            if random.random() < 0.8:  # 80% chance
                self.redis_client.incr('website:page_views')
            
            # Unique visitors (simplified - just random chance)
            if random.random() < 0.3:  # 30% chance
                self.redis_client.incr('website:unique_visitors')
            
            # Button clicks
            if random.random() < 0.4:  # 40% chance
                self.redis_client.incr('website:button_clicks')
            
            # API requests
            if random.random() < 0.6:  # 60% chance
                self.redis_client.incr('api:total_requests')
            
            # Occasional errors
            if random.random() < 0.05:  # 5% chance
                self.redis_client.incr('errors:404_count')
            
            # Downloads
            if random.random() < 0.2:  # 20% chance
                self.redis_client.incr('downloads:total')
        
        # Display current counter values
        print(f"\n📈 Current Counter Values:")
        for counter_key, description in counters.items():
            try:
                count = self.redis_client.get(counter_key) or 0
                print(f"   {description}: {count}")
                self.stats['counters_created'] += 1
            except Exception as e:
                print(f"   ❌ Error reading {counter_key}: {e}")
        
        # Demonstrate counter operations
        print(f"\n🛠️ Counter Operations Demo:")
        
        # Increment by different amounts
        self.redis_client.incrby('website:page_views', 5)
        print(f"   Added 5 page views: {self.redis_client.get('website:page_views')}")
        
        # Decrement
        self.redis_client.decr('website:button_clicks')
        print(f"   Removed 1 button click: {self.redis_client.get('website:button_clicks')}")
        
        # Set expiration on daily counters
        daily_key = f"daily:visitors:{datetime.now().strftime('%Y-%m-%d')}"
        self.redis_client.setex(daily_key, 86400, 100)  # Expires in 24 hours
        ttl = self.redis_client.ttl(daily_key)
        print(f"   Daily counter with TTL: {ttl} seconds remaining")

    def fixed_window_rate_limit(self, user_id: str, action: str) -> Tuple[bool, Dict]:
        """Implement fixed window rate limiting"""
        if action not in self.rate_limits:
            return False, {'error': f'Unknown action: {action}'}
        
        config = self.rate_limits[action]
        limit = config['limit']
        window = config['window']
        
        # Create time-based key (fixed window)
        current_time = int(time.time())
        window_start = (current_time // window) * window
        key = f"rate_limit:{action}:{user_id}:{window_start}"
        
        try:
            # Get current count
            current_count = int(self.redis_client.get(key) or 0)
            
            if current_count >= limit:
                # Rate limit exceeded
                self.stats['blocked_requests'] += 1
                return False, {
                    'allowed': False,
                    'current_count': current_count,
                    'limit': limit,
                    'window_remaining': window - (current_time - window_start),
                    'message': f'Rate limit exceeded. Try again in {window - (current_time - window_start)} seconds'
                }
            
            # Increment counter and set expiration
            pipe = self.redis_client.pipeline()
            pipe.incr(key)
            pipe.expire(key, window)
            results = pipe.execute()
            
            new_count = results[0]
            self.stats['allowed_requests'] += 1
            self.stats['rate_limit_checks'] += 1
            
            return True, {
                'allowed': True,
                'current_count': new_count,
                'limit': limit,
                'remaining': limit - new_count,
                'window_remaining': window - (current_time - window_start)
            }
            
        except Exception as e:
            return False, {'error': f'Rate limit check failed: {e}'}

    def sliding_window_rate_limit(self, user_id: str, action: str) -> Tuple[bool, Dict]:
        """Implement sliding window rate limiting using sorted sets"""
        if action not in self.rate_limits:
            return False, {'error': f'Unknown action: {action}'}
        
        config = self.rate_limits[action]
        limit = config['limit']
        window = config['window']
        
        key = f"sliding_rate_limit:{action}:{user_id}"
        current_time = time.time()
        
        try:
            # Remove old entries outside the window
            self.redis_client.zremrangebyscore(key, 0, current_time - window)
            
            # Count current entries in window
            current_count = self.redis_client.zcard(key)
            
            if current_count >= limit:
                # Rate limit exceeded
                self.stats['blocked_requests'] += 1
                
                # Get oldest entry to calculate when user can try again
                oldest_entries = self.redis_client.zrange(key, 0, 0, withscores=True)
                next_allowed = oldest_entries[0][1] + window if oldest_entries else current_time
                
                return False, {
                    'allowed': False,
                    'current_count': current_count,
                    'limit': limit,
                    'next_allowed_in': max(0, int(next_allowed - current_time)),
                    'message': f'Rate limit exceeded. Try again in {max(0, int(next_allowed - current_time))} seconds'
                }
            
            # Add current request to sliding window
            self.redis_client.zadd(key, {str(current_time): current_time})
            self.redis_client.expire(key, window)
            
            self.stats['allowed_requests'] += 1
            self.stats['rate_limit_checks'] += 1
            
            return True, {
                'allowed': True,
                'current_count': current_count + 1,
                'limit': limit,
                'remaining': limit - (current_count + 1)
            }
            
        except Exception as e:
            return False, {'error': f'Sliding window check failed: {e}'}

    def api_rate_limiting_demo(self):
        """Demonstrate API rate limiting scenarios"""
        print("\n🚦 API Rate Limiting Demo")
        print("=" * 40)
        
        # Simulate multiple users making API requests
        users = ['user_001', 'user_002', 'user_003', 'api_client_A', 'mobile_app_B']
        
        print("📱 Simulating API requests from multiple users...")
        print(f"Rate limit: {self.rate_limits['api_requests']['limit']} requests per {self.rate_limits['api_requests']['window']} seconds")
        
        for round_num in range(3):
            print(f"\n🔄 Round {round_num + 1}:")
            
            for user in users:
                # Random number of requests per user
                requests_to_make = random.randint(1, 8)
                
                print(f"\n👤 {user} making {requests_to_make} requests:")
                
                for i in range(requests_to_make):
                    # Test fixed window rate limiting
                    allowed, info = self.fixed_window_rate_limit(user, 'api_requests')
                    
                    if allowed:
                        print(f"   ✅ Request {i+1}: ALLOWED ({info['remaining']} remaining)")
                    else:
                        print(f"   🚫 Request {i+1}: BLOCKED - {info['message']}")
                        break  # Stop making requests for this user
                    
                    time.sleep(0.1)  # Small delay between requests
            
            if round_num < 2:
                print(f"\n⏱️  Waiting 30 seconds before next round...")
                time.sleep(30)

    def sliding_window_demo(self):
        """Demonstrate sliding window rate limiting"""
        print("\n🪟 Sliding Window Rate Limiting Demo")
        print("=" * 45)
        
        user = "demo_user"
        action = "user_posts"
        
        print(f"👤 Testing sliding window for {user}")
        print(f"📝 Action: {action} - {self.rate_limits[action]['description']}")
        
        print(f"\n🧪 Making requests to test sliding window behavior...")
        
        for i in range(10):
            allowed, info = self.sliding_window_rate_limit(user, action)
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            if allowed:
                print(f"[{timestamp}] ✅ Post {i+1}: ALLOWED ({info['remaining']} remaining)")
            else:
                print(f"[{timestamp}] 🚫 Post {i+1}: BLOCKED - {info['message']}")
            
            # Wait between requests
            wait_time = random.uniform(10, 30)  # 10-30 seconds
            if i < 9:  # Don't wait after last request
                print(f"           ⏳ Waiting {wait_time:.1f} seconds...")
                time.sleep(wait_time)

    def user_action_throttling_demo(self):
        """Demonstrate user action throttling"""
        print("\n👤 User Action Throttling Demo")
        print("=" * 40)
        
        # Simulate different user actions
        actions = ['downloads', 'login_attempts']
        users = ['power_user', 'casual_user', 'new_user']
        
        for action in actions:
            print(f"\n📋 Testing {action}: {self.rate_limits[action]['description']}")
            
            for user in users:
                print(f"\n  👤 {user}:")
                
                # Each user tries to perform the action multiple times
                attempts = random.randint(3, 7)
                
                for i in range(attempts):
                    allowed, info = self.fixed_window_rate_limit(user, action)
                    
                    if allowed:
                        print(f"     ✅ Attempt {i+1}: SUCCESS ({info['remaining']} remaining)")
                    else:
                        print(f"     🚫 Attempt {i+1}: THROTTLED - {info['message']}")
                    
                    time.sleep(1)  # Small delay between attempts

    def real_time_dashboard(self):
        """Display real-time counter dashboard"""
        print("\n📊 Real-Time Dashboard")
        print("=" * 30)
        
        # Get all counter keys
        counter_keys = self.redis_client.keys("website:*") + self.redis_client.keys("api:*") + self.redis_client.keys("errors:*")
        
        if not counter_keys:
            print("📝 No counters found. Run the Simple Counter Demo first!")
            return
        
        print("🔄 Live counter updates (press Ctrl+C to stop)...")
        
        try:
            while True:
                print(f"\n📈 Dashboard - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print("-" * 50)
                
                for key in counter_keys:
                    try:
                        value = self.redis_client.get(key) or 0
                        # Clean up key name for display
                        display_name = key.replace('website:', '').replace('api:', '').replace('errors:', '').replace('_', ' ').title()
                        print(f"   {display_name}: {value}")
                    except Exception as e:
                        print(f"   ❌ Error reading {key}: {e}")
                
                # Add some random activity
                if random.random() < 0.7:  # 70% chance
                    random_key = random.choice(counter_keys)
                    self.redis_client.incr(random_key)
                
                time.sleep(2)  # Update every 2 seconds
                
        except KeyboardInterrupt:
            print(f"\n\n✋ Dashboard stopped by user")

    def show_statistics(self):
        """Display demo statistics and rate limiting info"""
        print("\n📊 Demo Statistics")
        print("=" * 30)
        
        print(f"🔢 Counter Operations:")
        print(f"   Counters created: {self.stats['counters_created']}")
        
        print(f"\n🚦 Rate Limiting:")
        print(f"   Rate limit checks: {self.stats['rate_limit_checks']}")
        print(f"   Allowed requests: {self.stats['allowed_requests']}")
        print(f"   Blocked requests: {self.stats['blocked_requests']}")
        
        if self.stats['rate_limit_checks'] > 0:
            block_rate = (self.stats['blocked_requests'] / self.stats['rate_limit_checks']) * 100
            print(f"   Block rate: {block_rate:.1f}%")
        
        # Show current rate limit configurations
        print(f"\n⚙️ Rate Limit Configurations:")
        for action, config in self.rate_limits.items():
            print(f"   {action}: {config['limit']} per {config['window']}s - {config['description']}")
        
        # Show active rate limit keys
        print(f"\n🔑 Active Rate Limit Keys:")
        rate_limit_keys = self.redis_client.keys("rate_limit:*") + self.redis_client.keys("sliding_rate_limit:*")
        
        if rate_limit_keys:
            for key in rate_limit_keys[:10]:  # Show first 10
                try:
                    if "sliding" in key:
                        count = self.redis_client.zcard(key)
                        print(f"   {key}: {count} entries")
                    else:
                        count = self.redis_client.get(key) or 0
                        ttl = self.redis_client.ttl(key)
                        print(f"   {key}: {count} (TTL: {ttl}s)")
                except Exception as e:
                    print(f"   ❌ {key}: Error - {e}")
        else:
            print("   No active rate limits found")

    def cleanup_demo_data(self):
        """Clean up demo counters and rate limits"""
        print("\n🧹 Cleaning up demo data...")
        
        # Patterns to clean up
        patterns = [
            "website:*",
            "api:*",
            "errors:*",
            "downloads:*",
            "daily:*",
            "rate_limit:*",
            "sliding_rate_limit:*"
        ]
        
        deleted_count = 0
        for pattern in patterns:
            try:
                keys = self.redis_client.keys(pattern)
                if keys:
                    deleted = self.redis_client.delete(*keys)
                    deleted_count += deleted
            except Exception as e:
                print(f"   ⚠️  Could not delete {pattern}: {e}")
        
        print(f"✅ Deleted {deleted_count} demo keys")
        
        # Reset statistics
        self.stats = {
            'counters_created': 0,
            'rate_limit_checks': 0,
            'blocked_requests': 0,
            'allowed_requests': 0
        }

    def interactive_demo(self):
        """Interactive demonstration of counter and rate limiting features"""
        while True:
            print(f"\n🔢 Redis Counter & Rate Limiting Demo")
            print("=" * 45)
            print("1. 🔢 Simple Counter Demo")
            print("2. 🚦 API Rate Limiting Demo")
            print("3. 🪟 Sliding Window Rate Limiting")
            print("4. 👤 User Action Throttling")
            print("5. 📊 Real-Time Dashboard")
            print("6. 📈 Show Statistics")
            print("7. 🧹 Clean Demo Data")
            print("8. 🚪 Exit")
            
            choice = input(f"\n👉 Select an option (1-8): ").strip()
            
            try:
                if choice == '1':
                    self.simple_counter_demo()
                elif choice == '2':
                    self.api_rate_limiting_demo()
                elif choice == '3':
                    self.sliding_window_demo()
                elif choice == '4':
                    self.user_action_throttling_demo()
                elif choice == '5':
                    self.real_time_dashboard()
                elif choice == '6':
                    self.show_statistics()
                elif choice == '7':
                    self.cleanup_demo_data()
                elif choice == '8':
                    print("\n👋 Thanks for exploring Redis Counters & Rate Limiting!")
                    break
                else:
                    print("❌ Invalid option. Please try again.")
                    
            except KeyboardInterrupt:
                print(f"\n\n👋 Demo interrupted by user")
                break
            except Exception as e:
                print(f"\n❌ Error during demo: {e}")
                print("💡 Please check your Redis connection")

def main():
    """Main execution function"""
    try:
        # Initialize the counter and rate limiting demo
        demo = RedisCounterRateLimitDemo()
        
        print("\nThis demo showcases practical Redis patterns for:")
        print("• Simple counters for analytics and monitoring")
        print("• API rate limiting to prevent abuse")
        print("• User action throttling and quota management")
        print("• Real-time dashboard updates")
        print("• Fixed window and sliding window algorithms")
        
        # Start interactive demo
        demo.interactive_demo()
        
    except KeyboardInterrupt:
        print(f"\n\n👋 Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print(f"💡 Please check your Redis connection and configuration")

if __name__ == "__main__":
    main()