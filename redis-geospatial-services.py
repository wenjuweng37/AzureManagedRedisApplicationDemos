#!/usr/bin/env python3
"""
Redis Geospatial Services Demo - Interactive Location-Based Services

This script demonstrates Redis geospatial capabilities including:
- Location storage and management
- Nearby location search
- Distance calculations
- Delivery radius functionality
- Location-based recommendations
- Interactive exploration of geospatial features

Features:
- Real-world location data (restaurants, stores, etc.)
- Multiple search patterns (radius, bounding box)
- Distance calculations between points
- Interactive menu system
- Performance metrics and diagnostics

Usage:
    python redis-geospatial-services.py
"""

import redis
import json
import time
import math
import random
from datetime import datetime
from typing import List, Dict, Tuple, Optional
import os
from dotenv import load_dotenv
from redis_entraid.cred_provider import create_from_default_azure_credential

# Load environment variables
load_dotenv()

class RedisGeospatialDemo:
    def __init__(self):
        """Initialize Redis connection and demo data"""
        self.setup_redis_connection()
        self.demo_data = self.get_demo_locations()
        self.session_stats = {
            'searches_performed': 0,
            'locations_added': 0,
            'distances_calculated': 0,
            'start_time': time.time()
        }
        
    def setup_redis_connection(self):
        """Setup Redis connection with Azure Entra ID authentication"""
        try:
            redis_host = os.getenv('AZURE_REDIS_HOST', 'localhost')
            redis_port = int(os.getenv('AZURE_REDIS_PORT', 6379))
            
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
            
        except Exception as e:
            print(f"❌ Redis connection failed: {e}")
            print("💡 Please check your .env file and Redis configuration")
            raise

    def get_demo_locations(self) -> Dict[str, List[Dict]]:
        """Get demo location data for different categories"""
        return {
            'restaurants': [
                # Seattle Area Restaurants
                {'name': 'The Space Needle Restaurant', 'lat': 47.6205, 'lon': -122.3493, 'rating': 4.2, 'cuisine': 'American'},
                {'name': 'Pike Place Chowder', 'lat': 47.6087, 'lon': -122.3403, 'rating': 4.5, 'cuisine': 'Seafood'},
                {'name': 'Canlis', 'lat': 47.6426, 'lon': -122.3467, 'rating': 4.8, 'cuisine': 'Fine Dining'},
                {'name': 'Serious Pie', 'lat': 47.6139, 'lon': -122.3424, 'rating': 4.3, 'cuisine': 'Pizza'},
                {'name': 'Pasta & Co', 'lat': 47.6062, 'lon': -122.3321, 'rating': 4.1, 'cuisine': 'Italian'},
                {'name': 'Uwajimaya', 'lat': 47.5952, 'lon': -122.3249, 'rating': 4.4, 'cuisine': 'Asian'},
                {'name': 'Starbucks Reserve Roastery', 'lat': 47.6169, 'lon': -122.3253, 'rating': 4.6, 'cuisine': 'Coffee'},
                {'name': 'Dahlia Lounge', 'lat': 47.6089, 'lon': -122.3376, 'rating': 4.4, 'cuisine': 'Pacific Northwest'},
                # New York Area Restaurants
                {'name': 'Le Bernardin', 'lat': 40.7614, 'lon': -73.9776, 'rating': 4.9, 'cuisine': 'French Seafood'},
                {'name': 'Katz\'s Delicatessen', 'lat': 40.7223, 'lon': -73.9874, 'rating': 4.4, 'cuisine': 'Deli'},
                {'name': 'Peter Luger Steak House', 'lat': 40.7081, 'lon': -73.9622, 'rating': 4.6, 'cuisine': 'Steakhouse'},
                {'name': 'Joe\'s Pizza', 'lat': 40.7282, 'lon': -74.0021, 'rating': 4.2, 'cuisine': 'Pizza'},
                {'name': 'Russ & Daughters', 'lat': 40.7223, 'lon': -73.9887, 'rating': 4.5, 'cuisine': 'Jewish'},
                {'name': 'The Halal Guys', 'lat': 40.7614, 'lon': -73.9776, 'rating': 4.3, 'cuisine': 'Middle Eastern'},
                # New Jersey Area
                {'name': 'White Manna', 'lat': 40.7649, 'lon': -74.0359, 'rating': 4.1, 'cuisine': 'American'},
                {'name': 'Casa Dante', 'lat': 40.7282, 'lon': -74.0776, 'rating': 4.4, 'cuisine': 'Italian'},
            ],
            'stores': [
                # Seattle Area Stores
                {'name': 'Amazon Go', 'lat': 47.6205, 'lon': -122.3368, 'type': 'Convenience', 'hours': '24/7'},
                {'name': 'REI Flagship Store', 'lat': 47.6227, 'lon': -122.3364, 'type': 'Outdoor Gear', 'hours': '10-9'},
                {'name': 'Nordstrom Downtown', 'lat': 47.6117, 'lon': -122.3394, 'type': 'Department Store', 'hours': '10-8'},
                {'name': 'Whole Foods Market', 'lat': 47.6242, 'lon': -122.3467, 'type': 'Grocery', 'hours': '7-10'},
                {'name': 'Target', 'lat': 47.6145, 'lon': -122.3166, 'type': 'Retail', 'hours': '8-10'},
                {'name': 'Best Buy', 'lat': 47.6023, 'lon': -122.3320, 'type': 'Electronics', 'hours': '10-9'},
                # New York Area Stores
                {'name': 'Macy\'s Herald Square', 'lat': 40.7505, 'lon': -73.9876, 'type': 'Department Store', 'hours': '10-10'},
                {'name': 'Apple Store Fifth Avenue', 'lat': 40.7637, 'lon': -73.9721, 'type': 'Electronics', 'hours': '24/7'},
                {'name': 'Whole Foods Tribeca', 'lat': 40.7189, 'lon': -74.0089, 'type': 'Grocery', 'hours': '7-11'},
                {'name': 'Target East River', 'lat': 40.7282, 'lon': -73.9942, 'type': 'Retail', 'hours': '8-10'},
                # New Jersey Area
                {'name': 'Newport Centre', 'lat': 40.7282, 'lon': -74.0337, 'type': 'Shopping Mall', 'hours': '10-9'},
                {'name': 'ShopRite', 'lat': 40.7649, 'lon': -74.0776, 'type': 'Grocery', 'hours': '6-12'},
            ],
            'delivery_hubs': [
                # Seattle Area Hubs
                {'name': 'Downtown Seattle Hub', 'lat': 47.6089, 'lon': -122.3356, 'capacity': 500, 'radius_km': 5},
                {'name': 'Capitol Hill Hub', 'lat': 47.6205, 'lon': -122.3212, 'capacity': 300, 'radius_km': 3},
                {'name': 'Ballard Hub', 'lat': 47.6677, 'lon': -122.3834, 'capacity': 200, 'radius_km': 4},
                {'name': 'Fremont Hub', 'lat': 47.6505, 'lon': -122.3493, 'capacity': 250, 'radius_km': 3.5},
                # New York Area Hubs
                {'name': 'Manhattan Midtown Hub', 'lat': 40.7589, 'lon': -73.9851, 'capacity': 800, 'radius_km': 3},
                {'name': 'Lower Manhattan Hub', 'lat': 40.7282, 'lon': -74.0021, 'capacity': 600, 'radius_km': 4},
                {'name': 'Brooklyn Hub', 'lat': 40.6892, 'lon': -73.9442, 'capacity': 400, 'radius_km': 5},
                # New Jersey Area Hubs
                {'name': 'Jersey City Hub', 'lat': 40.7282, 'lon': -74.0776, 'capacity': 300, 'radius_km': 6},
                {'name': 'Newark Hub', 'lat': 40.7362, 'lon': -74.1724, 'capacity': 450, 'radius_km': 8},
            ],
            'landmarks': [
                # Seattle Area Landmarks
                {'name': 'Pike Place Market', 'lat': 47.6087, 'lon': -122.3403, 'type': 'Market', 'established': 1907},
                {'name': 'Seattle Waterfront', 'lat': 47.6062, 'lon': -122.3405, 'type': 'Attraction', 'established': 1800},
                {'name': 'Kerry Park', 'lat': 47.6295, 'lon': -122.3598, 'type': 'Park', 'established': 1927},
                {'name': 'Discovery Park', 'lat': 47.6583, 'lon': -122.4014, 'type': 'Park', 'established': 1973},
                # New York Area Landmarks
                {'name': 'Times Square', 'lat': 40.7580, 'lon': -73.9855, 'type': 'Square', 'established': 1904},
                {'name': 'Central Park', 'lat': 40.7829, 'lon': -73.9654, 'type': 'Park', 'established': 1857},
                {'name': 'Brooklyn Bridge', 'lat': 40.7061, 'lon': -73.9969, 'type': 'Bridge', 'established': 1883},
                {'name': 'Statue of Liberty', 'lat': 40.6892, 'lon': -74.0445, 'type': 'Monument', 'established': 1886},
                # New Jersey Area Landmarks
                {'name': 'Liberty State Park', 'lat': 40.7081, 'lon': -74.0431, 'type': 'Park', 'established': 1976},
                {'name': 'Ellis Island', 'lat': 40.6995, 'lon': -74.0395, 'type': 'Historic Site', 'established': 1892},
            ]
        }

    def populate_demo_data(self):
        """Populate Redis with demo location data"""
        print("\n🌍 Populating demo location data...")
        
        total_locations = 0
        for category, locations in self.demo_data.items():
            key = f"locations:{category}"
            
            # Clear existing data
            self.redis_client.delete(key)
            
            # Add locations using GEOADD
            for location in locations:
                self.redis_client.geoadd(
                    key,
                    (location['lon'], location['lat'], location['name'])
                )
                
                # Store additional metadata in a separate hash
                metadata_key = f"location_meta:{category}:{location['name']}"
                metadata = {k: str(v) for k, v in location.items() if k not in ['lat', 'lon', 'name']}
                if metadata:
                    self.redis_client.hset(metadata_key, mapping=metadata)
                
                total_locations += 1
                self.session_stats['locations_added'] += 1
        
        print(f"✅ Added {total_locations} locations across {len(self.demo_data)} categories")
        
        # Set expiration for demo data (1 hour)
        for category in self.demo_data.keys():
            self.redis_client.expire(f"locations:{category}", 3600)

    def search_nearby_locations(self, lat: float, lon: float, radius_km: float, 
                              category: str = 'restaurants', limit: int = 10) -> List[Dict]:
        """Search for nearby locations within radius"""
        key = f"locations:{category}"
        
        try:
            # Use GEORADIUS to find nearby locations
            results = self.redis_client.georadius(
                key, lon, lat, radius_km, unit='km',
                withdist=True, withcoord=True, count=limit, sort='ASC'
            )
            
            nearby_locations = []
            for result in results:
                name = result[0]
                distance = float(result[1])
                coordinates = result[2]
                
                # Get metadata
                metadata_key = f"location_meta:{category}:{name}"
                metadata = self.redis_client.hgetall(metadata_key)
                
                location_info = {
                    'name': name,
                    'distance_km': round(distance, 2),
                    'latitude': float(coordinates[1]),
                    'longitude': float(coordinates[0]),
                    'metadata': metadata
                }
                nearby_locations.append(location_info)
            
            self.session_stats['searches_performed'] += 1
            return nearby_locations
            
        except Exception as e:
            print(f"❌ Error searching nearby locations: {e}")
            return []

    def calculate_distance_between_points(self, name1: str, name2: str, category: str = 'restaurants') -> Optional[float]:
        """Calculate distance between two named locations"""
        key = f"locations:{category}"
        
        try:
            # Use GEODIST to calculate distance
            distance = self.redis_client.geodist(key, name1, name2, unit='km')
            
            if distance is not None:
                self.session_stats['distances_calculated'] += 1
                return float(distance)
            else:
                return None
                
        except Exception as e:
            print(f"❌ Error calculating distance: {e}")
            return None

    def find_delivery_coverage(self, customer_lat: float, customer_lon: float) -> List[Dict]:
        """Find which delivery hubs can serve a customer location"""
        delivery_info = []
        
        for hub in self.demo_data['delivery_hubs']:
            # Calculate distance to hub
            distance = self.haversine_distance(
                customer_lat, customer_lon,
                hub['lat'], hub['lon']
            )
            
            # Check if within delivery radius
            can_deliver = distance <= hub['radius_km']
            
            delivery_info.append({
                'hub_name': hub['name'],
                'distance_km': round(distance, 2),
                'can_deliver': can_deliver,
                'capacity': hub['capacity'],
                'delivery_radius': hub['radius_km']
            })
        
        # Sort by distance
        delivery_info.sort(key=lambda x: x['distance_km'])
        return delivery_info

    def get_location_recommendations(self, current_lat: float, current_lon: float, 
                                   category: str = 'restaurants', preferences: List[str] = None) -> List[Dict]:
        """Get personalized location recommendations based on preferences and proximity"""
        nearby = self.search_nearby_locations(current_lat, current_lon, 5.0, category, 20)
        
        if not preferences:
            return nearby[:5]
        
        # Score locations based on preferences and distance
        scored_locations = []
        for location in nearby:
            score = 0
            
            # Distance score (closer is better)
            distance_score = max(0, 10 - location['distance_km'])
            score += distance_score
            
            # Preference matching score
            metadata = location['metadata']
            for pref in preferences:
                for key, value in metadata.items():
                    if pref.lower() in value.lower():
                        score += 5
            
            # Rating bonus if available
            if 'rating' in metadata:
                try:
                    rating = float(metadata['rating'])
                    score += rating * 2
                except:
                    pass
            
            location['recommendation_score'] = round(score, 2)
            scored_locations.append(location)
        
        # Sort by score
        scored_locations.sort(key=lambda x: x['recommendation_score'], reverse=True)
        return scored_locations[:5]

    def haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points using Haversine formula"""
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = (math.sin(dlat/2)**2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2)
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c

    def demonstrate_geospatial_features(self):
        """Demonstrate various geospatial features"""
        print("\n🧭 Redis Geospatial Features Demonstration")
        print("=" * 50)
        
        # Example location: Downtown Seattle
        demo_lat, demo_lon = 47.6089, -122.3356
        
        print(f"\n📍 Demo Location: Downtown Seattle ({demo_lat}, {demo_lon})")
        
        # 1. Nearby restaurants
        print("\n🍽️  Nearby Restaurants (within 2km):")
        restaurants = self.search_nearby_locations(demo_lat, demo_lon, 2.0, 'restaurants')
        for i, restaurant in enumerate(restaurants[:5], 1):
            metadata = restaurant['metadata']
            rating = metadata.get('rating', 'N/A')
            cuisine = metadata.get('cuisine', 'N/A')
            print(f"   {i}. {restaurant['name']}")
            print(f"      Distance: {restaurant['distance_km']}km | Rating: {rating} | Cuisine: {cuisine}")
        
        # 2. Nearby stores
        print("\n🏪 Nearby Stores (within 1.5km):")
        stores = self.search_nearby_locations(demo_lat, demo_lon, 1.5, 'stores')
        for i, store in enumerate(stores[:3], 1):
            metadata = store['metadata']
            store_type = metadata.get('type', 'N/A')
            hours = metadata.get('hours', 'N/A')
            print(f"   {i}. {store['name']}")
            print(f"      Distance: {store['distance_km']}km | Type: {store_type} | Hours: {hours}")
        
        # 3. Distance calculations
        print("\n📏 Distance Calculations:")
        if len(restaurants) >= 2:
            name1, name2 = restaurants[0]['name'], restaurants[1]['name']
            distance = self.calculate_distance_between_points(name1, name2, 'restaurants')
            if distance:
                print(f"   Distance between '{name1}' and '{name2}': {distance:.2f}km")
        
        # 4. Delivery coverage
        print("\n🚚 Delivery Coverage Analysis:")
        delivery_info = self.find_delivery_coverage(demo_lat, demo_lon)
        for hub in delivery_info:
            status = "✅ Available" if hub['can_deliver'] else "❌ Out of range"
            print(f"   {hub['hub_name']}: {hub['distance_km']}km away | {status}")
        
        # 5. Personalized recommendations
        print("\n⭐ Personalized Recommendations (preferences: seafood, fine dining):")
        recommendations = self.get_location_recommendations(
            demo_lat, demo_lon, 'restaurants', ['seafood', 'fine dining']
        )
        for i, rec in enumerate(recommendations[:3], 1):
            metadata = rec['metadata']
            cuisine = metadata.get('cuisine', 'N/A')
            rating = metadata.get('rating', 'N/A')
            print(f"   {i}. {rec['name']} (Score: {rec['recommendation_score']})")
            print(f"      {rec['distance_km']}km | {cuisine} | Rating: {rating}")

    def interactive_location_search(self):
        """Interactive location search interface"""
        print("\n🔍 Interactive Location Search")
        print("=" * 40)
        
        try:
            # Get user input
            lat = float(input("Enter latitude (e.g., 47.6089): ") or "47.6089")
            lon = float(input("Enter longitude (e.g., -122.3356): ") or "-122.3356")
            radius = float(input("Enter search radius in km (e.g., 2.0): ") or "2.0")
            
            print("\nAvailable categories:")
            categories = list(self.demo_data.keys())
            for i, cat in enumerate(categories, 1):
                print(f"   {i}. {cat}")
            
            cat_choice = input(f"Choose category (1-{len(categories)}) or press Enter for restaurants: ") or "1"
            category = categories[int(cat_choice) - 1]
            
            # Perform search
            print(f"\n🔍 Searching for {category} within {radius}km of ({lat}, {lon})...")
            results = self.search_nearby_locations(lat, lon, radius, category)
            
            if results:
                print(f"\n✅ Found {len(results)} locations:")
                for i, location in enumerate(results, 1):
                    print(f"\n   {i}. {location['name']}")
                    print(f"      📍 Distance: {location['distance_km']}km")
                    print(f"      🌐 Coordinates: ({location['latitude']:.4f}, {location['longitude']:.4f})")
                    
                    if location['metadata']:
                        print("      📝 Details:")
                        for key, value in location['metadata'].items():
                            print(f"         {key.title()}: {value}")
            else:
                print("❌ No locations found in the specified area")
                
        except ValueError:
            print("❌ Invalid input. Please enter valid numbers.")
        except Exception as e:
            print(f"❌ Error during search: {e}")

    def show_performance_stats(self):
        """Display session performance statistics"""
        elapsed_time = time.time() - self.session_stats['start_time']
        
        print(f"\n📊 Session Performance Statistics")
        print("=" * 40)
        print(f"⏱️  Session Duration: {elapsed_time:.1f} seconds")
        print(f"🔍 Searches Performed: {self.session_stats['searches_performed']}")
        print(f"📍 Locations Added: {self.session_stats['locations_added']}")
        print(f"📏 Distance Calculations: {self.session_stats['distances_calculated']}")
        
        if self.session_stats['searches_performed'] > 0:
            avg_search_time = elapsed_time / self.session_stats['searches_performed']
            print(f"⚡ Average Search Time: {avg_search_time:.2f} seconds")

    def show_redis_geospatial_info(self):
        """Display information about Redis geospatial commands"""
        print("\n🧭 Redis Geospatial Commands Reference")
        print("=" * 50)
        
        commands_info = [
            ("GEOADD", "Add latitude/longitude/name entries to specified key"),
            ("GEORADIUS", "Query for members within radius of given coordinates"),
            ("GEORADIUSBYMEMBER", "Query for members within radius of existing member"),
            ("GEODIST", "Calculate distance between two members"),
            ("GEOHASH", "Get geohash strings representing positions"),
            ("GEOPOS", "Get longitude/latitude coordinates of members"),
        ]
        
        for cmd, desc in commands_info:
            print(f"📋 {cmd:20} - {desc}")
        
        print(f"\n💡 Current Redis Key Structure:")
        for category in self.demo_data.keys():
            key = f"locations:{category}"
            count = self.redis_client.zcard(key)  # Geospatial data is stored as sorted set
            print(f"   🔑 {key}: {count} locations")

    def run_interactive_demo(self):
        """Run the interactive geospatial demo"""
        print("🌍 Redis Geospatial Services Demo")
        print("=" * 50)
        print("Demonstrating location-based services with Azure Managed Redis")
        print("Features: nearby search, distance calculation, delivery coverage")
        
        # Populate demo data
        self.populate_demo_data()
        
        while True:
            print(f"\n🧭 Geospatial Demo Menu")
            print("=" * 30)
            print("1. 🎯 Run Feature Demonstration")
            print("2. 🔍 Interactive Location Search")
            print("3. 📏 Calculate Distance Between Locations")
            print("4. 🚚 Check Delivery Coverage")
            print("5. ⭐ Get Personalized Recommendations")
            print("6. 📊 Show Performance Stats")
            print("7. 📋 Redis Geospatial Commands Info")
            print("8. 🔄 Refresh Demo Data")
            print("9. ❌ Exit")
            
            choice = input("\n👉 Enter your choice (1-9): ").strip()
            
            if choice == '1':
                self.demonstrate_geospatial_features()
            elif choice == '2':
                self.interactive_location_search()
            elif choice == '3':
                self.interactive_distance_calculation()
            elif choice == '4':
                self.interactive_delivery_check()
            elif choice == '5':
                self.interactive_recommendations()
            elif choice == '6':
                self.show_performance_stats()
            elif choice == '7':
                self.show_redis_geospatial_info()
            elif choice == '8':
                self.populate_demo_data()
            elif choice == '9':
                print("\n👋 Thank you for exploring Redis Geospatial Services!")
                break
            else:
                print("❌ Invalid choice. Please select 1-9.")

    def interactive_distance_calculation(self):
        """Interactive distance calculation between named locations"""
        print("\n📏 Distance Calculator")
        print("=" * 30)
        
        # Show available categories and locations
        for category, locations in self.demo_data.items():
            print(f"\n📂 {category.title()}:")
            for i, loc in enumerate(locations[:5], 1):  # Show first 5
                print(f"   {i}. {loc['name']}")
        
        try:
            category = input("\nEnter category (restaurants, stores, landmarks, delivery_hubs): ").strip()
            if category not in self.demo_data:
                print("❌ Invalid category")
                return
            
            name1 = input("Enter first location name: ").strip()
            name2 = input("Enter second location name: ").strip()
            
            distance = self.calculate_distance_between_points(name1, name2, category)
            if distance:
                print(f"\n✅ Distance between '{name1}' and '{name2}': {distance:.2f}km")
            else:
                print("❌ Could not calculate distance. Check location names.")
                
        except Exception as e:
            print(f"❌ Error: {e}")

    def interactive_delivery_check(self):
        """Interactive delivery coverage checker"""
        print("\n🚚 Delivery Coverage Checker")
        print("=" * 35)
        
        try:
            lat = float(input("Enter customer latitude: "))
            lon = float(input("Enter customer longitude: "))
            
            print(f"\n🔍 Checking delivery coverage for ({lat}, {lon})...")
            
            coverage = self.find_delivery_coverage(lat, lon)
            
            print(f"\n📦 Delivery Hub Analysis:")
            available_hubs = []
            
            for hub in coverage:
                status = "✅ Available" if hub['can_deliver'] else "❌ Out of range"
                print(f"\n   🏢 {hub['hub_name']}")
                print(f"      📍 Distance: {hub['distance_km']}km")
                print(f"      📦 Capacity: {hub['capacity']} orders/day")
                print(f"      🎯 Delivery Radius: {hub['delivery_radius']}km")
                print(f"      📋 Status: {status}")
                
                if hub['can_deliver']:
                    available_hubs.append(hub)
            
            if available_hubs:
                closest_hub = min(available_hubs, key=lambda x: x['distance_km'])
                print(f"\n⭐ Recommended Hub: {closest_hub['hub_name']} ({closest_hub['distance_km']}km away)")
            else:
                print(f"\n❌ No delivery hubs can serve this location")
                
        except ValueError:
            print("❌ Invalid coordinates. Please enter valid numbers.")

    def interactive_recommendations(self):
        """Interactive personalized recommendations"""
        print("\n⭐ Personalized Recommendations")
        print("=" * 35)
        
        try:
            lat = float(input("Enter your latitude: "))
            lon = float(input("Enter your longitude: "))
            
            print("\nAvailable categories:")
            categories = ['restaurants', 'stores', 'landmarks']
            for i, cat in enumerate(categories, 1):
                print(f"   {i}. {cat}")
            
            cat_choice = input("Choose category (1-3): ").strip()
            category = categories[int(cat_choice) - 1]
            
            print(f"\nEnter your preferences (comma-separated):")
            if category == 'restaurants':
                print("Examples: seafood, italian, fine dining, pizza, coffee")
            elif category == 'stores':
                print("Examples: electronics, grocery, outdoor, retail")
            else:
                print("Examples: park, market, attraction")
            
            prefs_input = input("Preferences: ").strip()
            preferences = [p.strip() for p in prefs_input.split(',') if p.strip()]
            
            print(f"\n🔍 Finding {category} recommendations...")
            recommendations = self.get_location_recommendations(lat, lon, category, preferences)
            
            if recommendations:
                print(f"\n⭐ Top {len(recommendations)} Recommendations:")
                for i, rec in enumerate(recommendations, 1):
                    metadata = rec['metadata']
                    print(f"\n   {i}. {rec['name']} (Score: {rec['recommendation_score']})")
                    print(f"      📍 Distance: {rec['distance_km']}km")
                    print(f"      🌐 Location: ({rec['latitude']:.4f}, {rec['longitude']:.4f})")
                    
                    if metadata:
                        print("      📝 Details:")
                        for key, value in metadata.items():
                            print(f"         {key.title()}: {value}")
            else:
                print("❌ No recommendations found")
                
        except (ValueError, IndexError):
            print("❌ Invalid input. Please try again.")

def main():
    """Main function to run the geospatial demo"""
    try:
        demo = RedisGeospatialDemo()
        demo.run_interactive_demo()
    except KeyboardInterrupt:
        print(f"\n\n👋 Demo interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Error running demo: {e}")
        print("💡 Please check your Redis connection and try again.")

if __name__ == "__main__":
    main()