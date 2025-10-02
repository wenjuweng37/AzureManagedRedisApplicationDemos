# ==============================================================================
# 🔍 Redis Cache Data Examination Tool - Enhanced Version
# ==============================================================================
# Purpose: Comprehensive Redis cache analysis and data retrieval utility
# Features:
# - Count keys and group by type
# - Handle encoded/embedded data
# - Retrieve values by key ID
# - Decode binary embeddings and JSON data
# - Interactive key exploration
# ==============================================================================

import os
import redis
import json
import base64
import hashlib
import numpy as np
from collections import defaultdict, Counter
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv

# Load environment variables
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(override=True)

# ---------- Redis Connection Setup ----------
redis_host = os.getenv("AZURE_REDIS_HOST")
redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))

credential_provider = create_from_default_azure_credential(
    ("https://redis.azure.com/.default",),
)

# Text client for most operations
redis_client = redis.Redis(
    host=redis_host,
    port=redis_port,
    ssl=True,
    decode_responses=True,
    credential_provider=credential_provider,
)

# Binary client for embeddings and binary data
binary_client = redis.Redis(
    host=redis_host,
    port=redis_port,
    ssl=True,
    decode_responses=False,  # Keep binary data as bytes
    credential_provider=credential_provider,
)

# ---------- Core Analysis Functions ----------

def count_keys():
    """Count total number of keys in Redis"""
    try:
        keys = redis_client.keys("*")
        count = len(keys)
        print(f"📊 Total Keys in Redis: {count}")
        return count
    except Exception as e:
        print(f"❌ Error counting keys: {e}")
        return 0

def group_keys_by_type():
    """Group keys by Redis data type and key pattern"""
    print("\n🔍 Grouping Keys by Type and Pattern:")
    print("=" * 60)
    
    try:
        keys = redis_client.keys("*")
        if not keys:
            print("No keys found in Redis")
            return {}
        
        # Group by Redis data type
        type_groups = defaultdict(list)
        pattern_groups = defaultdict(list)
        
        for key in keys:
            # Get Redis data type
            key_type = redis_client.type(key)
            type_groups[key_type].append(key)
            
            # Group by key pattern/prefix
            if ":" in key:
                prefix = key.split(":")[0]
                pattern_groups[prefix].append(key)
            else:
                pattern_groups["no_prefix"].append(key)
        
        # Display results
        print("📋 By Redis Data Type:")
        for data_type, keys_list in type_groups.items():
            print(f"   {data_type.upper()}: {len(keys_list)} keys")
            for key in sorted(keys_list)[:5]:  # Show first 5 keys
                print(f"      - {key}")
            if len(keys_list) > 5:
                print(f"      ... and {len(keys_list) - 5} more")
        
        print("\n🏷️ By Key Pattern/Prefix:")
        for pattern, keys_list in pattern_groups.items():
            print(f"   {pattern}: {len(keys_list)} keys")
            for key in sorted(keys_list)[:3]:  # Show first 3 keys
                print(f"      - {key}")
            if len(keys_list) > 3:
                print(f"      ... and {len(keys_list) - 3} more")
        
        return {"types": dict(type_groups), "patterns": dict(pattern_groups)}
        
    except Exception as e:
        print(f"❌ Error grouping keys: {e}")
        return {}

def list_all_keys(pattern="*", limit=None):
    """List all keys with optional pattern filtering and limit"""
    print(f"\n📝 Listing Keys (pattern: '{pattern}'):")
    print("=" * 60)
    
    try:
        if pattern == "*":
            keys = redis_client.keys("*")
        else:
            keys = redis_client.keys(pattern)
        
        if not keys:
            print(f"No keys found matching pattern: {pattern}")
            return []
        
        keys = sorted(keys)
        display_keys = keys[:limit] if limit else keys
        
        for i, key in enumerate(display_keys, 1):
            key_type = redis_client.type(key)
            ttl = redis_client.ttl(key)
            ttl_info = f"TTL: {ttl}s" if ttl > 0 else "No expiration" if ttl == -1 else "Expired"
            
            print(f"{i:3d}. {key}")
            print(f"      Type: {key_type} | {ttl_info}")
            
            # Show key content preview
            preview = get_key_preview(key, key_type)
            if preview:
                print(f"      Preview: {preview}")
        
        if limit and len(keys) > limit:
            print(f"\n... showing {limit} of {len(keys)} total keys")
            print(f"Use list_all_keys('{pattern}', limit=None) to see all keys")
        
        return keys
        
    except Exception as e:
        print(f"❌ Error listing keys: {e}")
        return []

def get_key_preview(key, key_type):
    """Get a preview of key content based on its type"""
    try:
        if key_type == "string":
            value = redis_client.get(key)
            if len(str(value)) > 100:
                return f"{str(value)[:100]}..."
            return str(value)
        elif key_type == "hash":
            fields = redis_client.hkeys(key)
            return f"Hash with fields: {', '.join(fields[:3])}{'...' if len(fields) > 3 else ''}"
        elif key_type == "list":
            length = redis_client.llen(key)
            return f"List with {length} items"
        elif key_type == "set":
            length = redis_client.scard(key)
            return f"Set with {length} members"
        elif key_type == "zset":
            length = redis_client.zcard(key)
            return f"Sorted set with {length} members"
        else:
            return f"Type: {key_type}"
    except:
        return "Preview unavailable"

def decode_embedded_data(key):
    """Decode embedded/encoded data from Redis keys"""
    original_key = key  # Preserve original case
    print(f"\n🔓 Decoding Embedded Data for: {original_key}")
    print("=" * 60)
    
    try:
        # Check if key exists, with case-insensitive fallback
        if not redis_client.exists(key):
            all_keys = redis_client.keys("*")
            case_matches = [k for k in all_keys if k.lower() == key.lower()]
            
            if case_matches:
                print(f"🔤 Using case-insensitive match: {case_matches[0]}")
                key = case_matches[0]  # Use the actual key
            else:
                print(f"❌ Key '{key}' does not exist in Redis")
                return {}
        
        key_type = redis_client.type(key)
        decoded_data = {}
        
        if key_type == "string":
            # First try binary client to check for binary data
            try:
                binary_value = binary_client.get(key)
                if binary_value:
                    print(f"� Binary Data Information:")
                    print(f"   Binary length: {len(binary_value)} bytes")
                    print(f"   Hex preview: {binary_value[:20].hex()}{'...' if len(binary_value) > 20 else ''}")
                    
                    # Check if it's a float32 array (embedding)
                    if len(binary_value) % 4 == 0:
                        try:
                            float_array = np.frombuffer(binary_value, dtype=np.float32)
                            if len(float_array) > 10:  # Likely an embedding
                                decoded_data["embedding"] = float_array
                                print(f"\n🧮 Vector Embedding Detected:")
                                print(f"   Dimensions: {len(float_array)}")
                                print(f"   Sample values: {float_array[:5].tolist()}")
                                print(f"   Data type: {float_array.dtype}")
                                print(f"   Shape: {float_array.shape}")
                                print(f"   Min value: {float_array.min():.6f}")
                                print(f"   Max value: {float_array.max():.6f}")
                                print(f"   Mean: {float_array.mean():.6f}")
                                print(f"   Standard deviation: {float_array.std():.6f}")
                                return decoded_data  # Return early if we successfully decoded embedding
                        except Exception as float_error:
                            print(f"   Float32 interpretation failed: {float_error}")
                    
                    # Try other binary interpretations
                    try:
                        # Check if it might be UTF-8 text that was stored as bytes
                        text_attempt = binary_value.decode('utf-8', errors='ignore')
                        if len(text_attempt) > 0 and text_attempt.isprintable():
                            print(f"\n📝 UTF-8 Text (from binary):")
                            print(f"   Content: {text_attempt[:200]}{'...' if len(text_attempt) > 200 else ''}")
                            decoded_data["utf8_text"] = text_attempt
                    except:
                        pass
                    
                    # Store binary data info
                    decoded_data["binary"] = {
                        "length": len(binary_value),
                        "hex_preview": binary_value[:50].hex(),
                        "is_binary": True
                    }
                    
            except Exception as binary_error:
                print(f"   Binary data access failed: {binary_error}")
            
            # Try text client for string data (only if binary didn't work)
            if not decoded_data.get("embedding") and not decoded_data.get("binary"):
                try:
                    raw_value = redis_client.get(key)
                    if raw_value is not None:
                        # Try JSON parsing
                        try:
                            json_data = json.loads(raw_value)
                            decoded_data["json"] = json_data
                            print("📄 JSON Data:")
                            print(json.dumps(json_data, indent=2))
                        except:
                            pass
                        
                        # Try base64 decoding
                        try:
                            if raw_value and len(raw_value) > 0:
                                base64_decoded = base64.b64decode(raw_value)
                                decoded_data["base64"] = base64_decoded
                                print("🔤 Base64 Decoded (hex):", base64_decoded.hex()[:100] + "..." if len(base64_decoded.hex()) > 100 else base64_decoded.hex())
                        except:
                            pass
                        
                        # Show raw data if nothing else worked
                        if not decoded_data:
                            decoded_data["raw"] = raw_value
                            print("📝 Raw String Data:")
                            print(f"   Value: {raw_value}")
                            print(f"   Length: {len(str(raw_value))} characters")
                except Exception as text_error:
                    print(f"   Text data access failed: {text_error}")
                    # If both binary and text failed, show the error
                    if not decoded_data:
                        print(f"   Key appears to contain data that cannot be decoded as text")
        
        elif key_type == "hash":
            # Handle hash with potential binary fields
            try:
                binary_hash = binary_client.hgetall(key)
                decoded_data["hash"] = {}
                print("🗂️ Hash Data Analysis:")
                
                for field, binary_value in binary_hash.items():
                    field_str = field.decode('utf-8', errors='ignore') if isinstance(field, bytes) else field
                    
                    # Try to decode as text first
                    try:
                        if isinstance(binary_value, bytes):
                            text_value = binary_value.decode('utf-8')
                            decoded_data["hash"][field_str] = text_value
                            
                            # Try JSON parsing
                            try:
                                json_data = json.loads(text_value)
                                print(f"   {field_str} (JSON): {json.dumps(json_data, indent=4)}")
                            except:
                                print(f"   {field_str}: {text_value}")
                        else:
                            decoded_data["hash"][field_str] = binary_value
                            print(f"   {field_str}: {binary_value}")
                            
                    except UnicodeDecodeError:
                        # This is binary data
                        decoded_data["hash"][field_str] = {"binary": True, "length": len(binary_value)}
                        print(f"   {field_str} (binary): {len(binary_value)} bytes")
                        
                        # Check if it's an embedding
                        if field_str == "embedding" and len(binary_value) % 4 == 0:
                            try:
                                float_array = np.frombuffer(binary_value, dtype=np.float32)
                                if len(float_array) > 10:
                                    decoded_data["hash"][field_str] = {
                                        "embedding": True,
                                        "dimensions": len(float_array),
                                        "sample_values": float_array[:5].tolist()
                                    }
                                    print(f"      🧮 Vector Embedding: {len(float_array)} dimensions")
                                    print(f"      Sample values: {float_array[:5].tolist()}")
                                    print(f"      Statistics: min={float_array.min():.6f}, max={float_array.max():.6f}")
                                else:
                                    print(f"      Float32 array: {float_array.tolist()}")
                            except Exception as embed_error:
                                print(f"      Hex: {binary_value[:20].hex()}{'...' if len(binary_value) > 20 else ''}")
                        else:
                            print(f"      Hex: {binary_value[:20].hex()}{'...' if len(binary_value) > 20 else ''}")
                
            except Exception as hash_error:
                print(f"❌ Hash analysis failed: {hash_error}")
                # Fallback to text client
                try:
                    hash_data = redis_client.hgetall(key)
                    decoded_data["hash"] = hash_data
                    print("🗂️ Hash Data (Text Mode):")
                    for field, value in hash_data.items():
                        print(f"   {field}: {value}")
                except Exception as fallback_error:
                    print(f"❌ Text fallback failed: {fallback_error}")
        
        return decoded_data
        
    except Exception as e:
        print(f"❌ Error decoding key '{key}': {e}")
        return {}

def get_value_by_key(key_id):
    """Retrieve and display the complete value for a specific key"""
    original_key = key_id  # Preserve original case
    print(f"\n🔍 Retrieving Value for Key: {original_key}")
    print("=" * 60)
    
    try:
        # Check if key exists (exact match first)
        if not redis_client.exists(key_id):
            print(f"❌ Key '{key_id}' does not exist in Redis")
            
            # Try case-insensitive search for similar keys
            all_keys = redis_client.keys("*")
            case_matches = [k for k in all_keys if k.lower() == key_id.lower()]
            
            if case_matches:
                print(f"\n🔤 Found case-insensitive match:")
                for match in case_matches[:5]:  # Show up to 5 matches
                    print(f"   - {match}")
                
                if len(case_matches) == 1:
                    print(f"\n🔄 Using exact match: {case_matches[0]}")
                    key_id = case_matches[0]  # Use the actual key
                else:
                    print(f"\n💡 Multiple matches found. Use exact key name:")
                    for i, match in enumerate(case_matches, 1):
                        print(f"   {i}. get {match}")
                    return None
                    
            else:
                # Look for partial matches
                partial_matches = [k for k in all_keys if key_id.lower() in k.lower()]
                if partial_matches:
                    print(f"\n🔍 Found keys containing '{key_id}':")
                    for match in sorted(partial_matches)[:10]:
                        print(f"   - {match}")
                    if len(partial_matches) > 10:
                        print(f"   ... and {len(partial_matches) - 10} more")
                    print(f"\n💡 Try: get <exact_key_name>")
                
                return None
        
        # Re-check existence with the potentially corrected key
        if not redis_client.exists(key_id):
            return None
        
        # Get key metadata
        key_type = redis_client.type(key_id)
        ttl = redis_client.ttl(key_id)
        
        print(f"📋 Key Metadata:")
        print(f"   Key: {key_id}")
        print(f"   Type: {key_type}")
        print(f"   TTL: {ttl}s" if ttl > 0 else f"   TTL: {'No expiration' if ttl == -1 else 'Expired'}")
        
        value_data = {}
        
        # Handle RedisTimeSeries keys
        if key_type == "TSDB-TYPE" or key_id.startswith("ts:"):
            try:
                print(f"\n📈 TimeSeries Data Analysis:")
                
                # Get TimeSeries info
                try:
                    ts_info = redis_client.execute_command("TS.INFO", key_id)
                    if ts_info:
                        print(f"   TimeSeries Info:")
                        # Parse the info response (it's a list of key-value pairs)
                        for i in range(0, len(ts_info), 2):
                            if i + 1 < len(ts_info):
                                key_name = ts_info[i].decode('utf-8') if isinstance(ts_info[i], bytes) else ts_info[i]
                                value = ts_info[i + 1].decode('utf-8') if isinstance(ts_info[i + 1], bytes) else ts_info[i + 1]
                                print(f"      {key_name}: {value}")
                except Exception as info_error:
                    print(f"   TS.INFO failed: {info_error}")
                
                # Get latest values (last 10 data points)
                try:
                    latest_data = redis_client.execute_command("TS.RANGE", key_id, "-", "+", "COUNT", 10)
                    if latest_data:
                        print(f"\n   📊 Latest Data Points (last 10):")
                        value_data["timeseries_data"] = []
                        for timestamp, value in latest_data:
                            from datetime import datetime
                            dt = datetime.fromtimestamp(timestamp / 1000)  # Convert from milliseconds
                            formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                            print(f"      {formatted_time}: {value}")
                            value_data["timeseries_data"].append({"timestamp": timestamp, "value": float(value), "datetime": formatted_time})
                except Exception as range_error:
                    print(f"   TS.RANGE failed: {range_error}")
                
                # Get aggregated data (if available)
                try:
                    # Try to get hourly averages for the last 24 hours
                    end_time = "*"  # Latest timestamp
                    start_time = "-"  # 24 hours ago would need calculation, using - for all data
                    hourly_avg = redis_client.execute_command("TS.RANGE", key_id, start_time, end_time, "AGGREGATION", "AVG", 3600000)  # 1 hour in ms
                    if hourly_avg and len(hourly_avg) > 0:
                        print(f"\n   📈 Hourly Averages (recent):")
                        for timestamp, avg_value in hourly_avg[-5:]:  # Show last 5 hours
                            from datetime import datetime
                            dt = datetime.fromtimestamp(timestamp / 1000)
                            formatted_time = dt.strftime("%Y-%m-%d %H:00")
                            print(f"      {formatted_time}: {avg_value:.2f}")
                except Exception as agg_error:
                    print(f"   Aggregation query failed: {agg_error}")
                
                return value_data
                
            except Exception as ts_error:
                print(f"❌ TimeSeries analysis failed: {ts_error}")
                print("   Falling back to regular key analysis...")
                # Continue with regular key processing
        
        if key_type == "string":
            # Try binary client first to detect binary data
            try:
                binary_value = binary_client.get(key_id)
                if binary_value:
                    print(f"\n� Binary Data Detected:")
                    print(f"   Binary length: {len(binary_value)} bytes")
                    print(f"   Hex preview: {binary_value[:20].hex()}{'...' if len(binary_value) > 20 else ''}")
                    
                    # Check if it's a float32 array (embedding)
                    if len(binary_value) % 4 == 0:
                        try:
                            float_array = np.frombuffer(binary_value, dtype=np.float32)
                            if len(float_array) > 10:
                                value_data["embedding"] = float_array.tolist()
                                print(f"   🧮 Vector Embedding ({len(float_array)} dimensions)")
                                print(f"   Sample values: {float_array[:10].tolist()}")
                                print(f"   Min: {float_array.min():.6f}, Max: {float_array.max():.6f}")
                                print(f"   Mean: {float_array.mean():.6f}, Std: {float_array.std():.6f}")
                                return value_data  # Return early for embeddings
                        except Exception as float_error:
                            print(f"   Float32 interpretation failed: {float_error}")
                    
                    # Try to decode as text
                    try:
                        text_from_binary = binary_value.decode('utf-8', errors='ignore')
                        if text_from_binary.isprintable():
                            print(f"   Text content (from binary): {text_from_binary[:100]}{'...' if len(text_from_binary) > 100 else ''}")
                    except:
                        pass
                    
                    value_data["binary"] = {
                        "length": len(binary_value),
                        "hex_preview": binary_value[:50].hex()
                    }
            except Exception as binary_error:
                print(f"   Binary access failed: {binary_error}")
            
            # Try text client if binary didn't reveal an embedding
            if not value_data.get("embedding"):
                try:
                    text_value = redis_client.get(key_id)
                    if text_value is not None:
                        value_data["text"] = text_value
                        
                        print(f"\n📝 String Value:")
                        print(f"   Raw: {text_value}")
                        print(f"   Length: {len(str(text_value))} characters")
                        
                        # Try JSON parsing
                        try:
                            json_data = json.loads(text_value)
                            value_data["parsed_json"] = json_data
                            print(f"\n📄 Parsed JSON:")
                            print(json.dumps(json_data, indent=2))
                        except:
                            print("   (Not valid JSON)")
                except Exception as text_error:
                    print(f"   Text access failed: {text_error}")
                    if not value_data:
                        print("   Key contains data that cannot be decoded as text")
        
        elif key_type == "hash":
            # Try binary client first to handle hash with binary fields
            try:
                binary_hash = binary_client.hgetall(key_id)
                print(f"\n🗂️ Hash Analysis (Binary Mode):")
                print(f"   Total fields: {len(binary_hash)}")
                
                text_fields = {}
                binary_fields = {}
                
                for field, binary_value in binary_hash.items():
                    field_str = field.decode('utf-8', errors='ignore') if isinstance(field, bytes) else field
                    
                    # Try to decode as text
                    try:
                        if isinstance(binary_value, bytes):
                            text_value = binary_value.decode('utf-8')
                            text_fields[field_str] = text_value
                        else:
                            text_fields[field_str] = binary_value
                    except UnicodeDecodeError:
                        # This is binary data
                        binary_fields[field_str] = binary_value
                
                # Display text fields
                if text_fields:
                    print(f"\n� Text Fields ({len(text_fields)}):")
                    value_data["text_fields"] = text_fields
                    for field, value in text_fields.items():
                        print(f"   {field}:")
                        try:
                            # Try to parse as JSON
                            json_value = json.loads(value)
                            print(f"      {json.dumps(json_value, indent=6)}")
                        except:
                            # Show as string
                            if len(str(value)) > 200:
                                print(f"      {str(value)[:200]}...")
                            else:
                                print(f"      {value}")
                
                # Display binary fields
                if binary_fields:
                    print(f"\n🔢 Binary Fields ({len(binary_fields)}):")
                    value_data["binary_fields"] = {}
                    for field, binary_value in binary_fields.items():
                        print(f"   {field}: {len(binary_value)} bytes")
                        value_data["binary_fields"][field] = {
                            "length": len(binary_value),
                            "hex_preview": binary_value[:20].hex()
                        }
                        
                        # Check if it's a vector embedding
                        if field == "embedding" and len(binary_value) % 4 == 0:
                            try:
                                float_array = np.frombuffer(binary_value, dtype=np.float32)
                                if len(float_array) > 5:
                                    print(f"      🧮 Vector Embedding ({len(float_array)} dimensions)")
                                    print(f"      Sample values: {float_array[:5].tolist()}")
                                    print(f"      Min: {float_array.min():.6f}, Max: {float_array.max():.6f}")
                                    print(f"      Mean: {float_array.mean():.6f}, Std: {float_array.std():.6f}")
                                    value_data["binary_fields"][field]["embedding_stats"] = {
                                        "dimensions": len(float_array),
                                        "min": float(float_array.min()),
                                        "max": float(float_array.max()),
                                        "mean": float(float_array.mean()),
                                        "std": float(float_array.std())
                                    }
                                else:
                                    print(f"      Float32 array: {float_array.tolist()}")
                            except Exception as embed_error:
                                print(f"      Hex: {binary_value[:20].hex()}{'...' if len(binary_value) > 20 else ''}")
                                print(f"      (Float32 decode failed: {embed_error})")
                        else:
                            print(f"      Hex: {binary_value[:20].hex()}{'...' if len(binary_value) > 20 else ''}")
                            
                            # Try other interpretations
                            if len(binary_value) == 4:
                                try:
                                    int_val = int.from_bytes(binary_value, byteorder='little')
                                    print(f"      As int32: {int_val}")
                                except:
                                    pass
                            elif len(binary_value) == 8:
                                try:
                                    import struct
                                    float_val = struct.unpack('d', binary_value)[0]
                                    print(f"      As double: {float_val}")
                                except:
                                    pass
                
            except Exception as hash_error:
                print(f"❌ Hash binary analysis failed: {hash_error}")
                
                # Fallback to text client
                try:
                    hash_data = redis_client.hgetall(key_id)
                    if hash_data:
                        value_data["hash_fields"] = hash_data
                        print(f"\n🗂️ Hash Fields (Text Mode) ({len(hash_data)} total):")
                        for field, value in hash_data.items():
                            print(f"   {field}: {value}")
                except Exception as text_fallback_error:
                    print(f"❌ Text fallback also failed: {text_fallback_error}")
        
        elif key_type in ["list", "set", "zset"]:
            if key_type == "list":
                items = redis_client.lrange(key_id, 0, -1)
                print(f"\n📋 List Items ({len(items)} total):")
            elif key_type == "set":
                items = redis_client.smembers(key_id)
                print(f"\n🔗 Set Members ({len(items)} total):")
            else:  # zset
                items = redis_client.zrange(key_id, 0, -1, withscores=True)
                print(f"\n📊 Sorted Set Members ({len(items)} total):")
            
            value_data["items"] = items
            for i, item in enumerate(items[:10], 1):  # Show first 10 items
                if key_type == "zset":
                    print(f"   {i}. {item[0]} (score: {item[1]})")
                else:
                    print(f"   {i}. {item}")
            
            if len(items) > 10:
                print(f"   ... and {len(items) - 10} more items")
        
        return value_data
        
    except Exception as e:
        print(f"❌ Error retrieving key '{key_id}': {e}")
        return None

def search_keys_by_pattern(pattern):
    """Search for keys matching a specific pattern"""
    print(f"\n🔍 Searching Keys with Pattern: '{pattern}'")
    print("=" * 60)
    
    try:
        keys = redis_client.keys(pattern)
        if not keys:
            print(f"No keys found matching pattern: {pattern}")
            
            # Suggest common patterns if search failed
            if not '*' in pattern and not '?' in pattern:
                print(f"\n💡 Suggestions:")
                print(f"   Try: *{pattern}* (contains '{pattern}')")
                print(f"   Try: {pattern}:* (starts with '{pattern}:')")
                print(f"   Try: *:{pattern} (ends with ':{pattern}')")
                
                # Try case-insensitive search
                all_keys = redis_client.keys("*")
                case_matches = [k for k in all_keys if pattern.lower() in k.lower()]
                if case_matches:
                    print(f"\n🔤 Case-insensitive matches found:")
                    for key in sorted(case_matches)[:10]:
                        print(f"   - {key}")
                    if len(case_matches) > 10:
                        print(f"   ... and {len(case_matches) - 10} more")
            
            return []
        
        print(f"Found {len(keys)} keys:")
        for i, key in enumerate(sorted(keys), 1):
            key_type = redis_client.type(key)
            ttl = redis_client.ttl(key)
            ttl_info = f"TTL: {ttl}s" if ttl > 0 else "No expiration" if ttl == -1 else "Expired"
            print(f"{i:3d}. {key} ({key_type}, {ttl_info})")
        
        return keys
        
    except Exception as e:
        print(f"❌ Error searching keys: {e}")
        return []

def find_keys_containing(text):
    """Find all keys containing the specified text (case-insensitive)"""
    print(f"\n🔍 Finding Keys Containing: '{text}' (case-insensitive)")
    print("=" * 60)
    
    try:
        all_keys = redis_client.keys("*")
        matching_keys = [k for k in all_keys if text.lower() in k.lower()]
        
        if not matching_keys:
            print(f"No keys found containing: {text}")
            return []
        
        print(f"Found {len(matching_keys)} keys containing '{text}':")
        for i, key in enumerate(sorted(matching_keys), 1):
            key_type = redis_client.type(key)
            ttl = redis_client.ttl(key)
            ttl_info = f"TTL: {ttl}s" if ttl > 0 else "No expiration" if ttl == -1 else "Expired"
            print(f"{i:3d}. {key} ({key_type}, {ttl_info})")
        
        return matching_keys
        
    except Exception as e:
        print(f"❌ Error searching keys: {e}")
        return []

def get_timeseries_data(ts_key, count=20):
    """Get TimeSeries data with detailed analysis"""
    original_key = ts_key
    print(f"\n📈 TimeSeries Analysis for: {original_key}")
    print("=" * 60)
    
    try:
        # Check if key exists (with case-insensitive fallback)
        if not redis_client.exists(ts_key):
            # Try case-insensitive match
            all_keys = redis_client.keys("*")
            case_matches = [k for k in all_keys if k.lower() == ts_key.lower()]
            
            if case_matches:
                print(f"🔤 Using case-insensitive match: {case_matches[0]}")
                ts_key = case_matches[0]
            else:
                print(f"❌ TimeSeries key '{ts_key}' does not exist")
                
                # Look for all TimeSeries keys (any pattern)
                ts_keys = []
                for key in all_keys:
                    try:
                        # Check if it's a TimeSeries by trying TS.INFO
                        redis_client.execute_command("TS.INFO", key)
                        ts_keys.append(key)
                    except:
                        # Not a TimeSeries key
                        continue
                
                if ts_keys:
                    print(f"\n🔍 Available TimeSeries keys:")
                    # Sort and show matches
                    sorted_keys = sorted(ts_keys)
                    for key in sorted_keys[:15]:  # Show more keys
                        print(f"   - {key}")
                    if len(sorted_keys) > 15:
                        print(f"   ... and {len(sorted_keys) - 15} more")
                    
                    # Look for partial matches
                    search_terms = ts_key.lower().replace("ts:", "").split(":")
                    partial_matches = []
                    for key in ts_keys:
                        key_lower = key.lower()
                        if any(term in key_lower for term in search_terms if term):
                            partial_matches.append(key)
                    
                    if partial_matches:
                        print(f"\n💡 Suggested matches for '{original_key}':")
                        for match in sorted(partial_matches)[:10]:
                            print(f"   ts {match}")
                
                return None
        
        # Verify it's actually a TimeSeries
        try:
            redis_client.execute_command("TS.INFO", ts_key)
        except Exception:
            print(f"❌ Key '{ts_key}' exists but is not a TimeSeries")
            key_type = redis_client.type(ts_key)
            print(f"   Key type: {key_type}")
            print(f"   Use 'get {ts_key}' for regular key analysis")
            return None
        
        # Get TimeSeries info
        try:
            ts_info = redis_client.execute_command("TS.INFO", ts_key)
            print(f"📋 TimeSeries Information:")
            
            info_dict = {}
            for i in range(0, len(ts_info), 2):
                if i + 1 < len(ts_info):
                    key_name = ts_info[i].decode('utf-8') if isinstance(ts_info[i], bytes) else str(ts_info[i])
                    value = ts_info[i + 1]
                    if isinstance(value, bytes):
                        value = value.decode('utf-8')
                    info_dict[key_name] = value
                    print(f"   {key_name}: {value}")
            
        except Exception as info_error:
            print(f"   TS.INFO error: {info_error}")
            info_dict = {}
        
        # Get recent data points
        try:
            print(f"\n📊 Recent Data Points (last {count}):")
            recent_data = redis_client.execute_command("TS.RANGE", ts_key, "-", "+", "COUNT", count)
            
            if recent_data:
                from datetime import datetime
                print(f"   Found {len(recent_data)} data points:")
                
                values = []
                for timestamp, value in recent_data:
                    dt = datetime.fromtimestamp(timestamp / 1000)
                    formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                    float_value = float(value)
                    values.append(float_value)
                    print(f"   {formatted_time}: {float_value}")
                
                # Show statistics
                if values:
                    print(f"\n📈 Statistics:")
                    print(f"   Count: {len(values)}")
                    print(f"   Min: {min(values):.2f}")
                    print(f"   Max: {max(values):.2f}")
                    print(f"   Average: {sum(values)/len(values):.2f}")
                    print(f"   Latest: {values[-1]:.2f}")
                    
                    if len(values) > 1:
                        change = values[-1] - values[0]
                        change_pct = (change / values[0]) * 100 if values[0] != 0 else 0
                        print(f"   Change: {change:+.2f} ({change_pct:+.1f}%)")
            else:
                print("   No data points found")
                
        except Exception as range_error:
            print(f"   TS.RANGE error: {range_error}")
        
        # Try to get aggregated data
        try:
            print(f"\n📈 Hourly Aggregation (recent hours):")
            hourly_data = redis_client.execute_command("TS.RANGE", ts_key, "-", "+", 
                                                     "AGGREGATION", "AVG", 3600000)  # 1 hour buckets
            
            if hourly_data and len(hourly_data) > 0:
                from datetime import datetime
                for timestamp, avg_value in hourly_data[-10:]:  # Last 10 hours
                    dt = datetime.fromtimestamp(timestamp / 1000)
                    formatted_time = dt.strftime("%Y-%m-%d %H:00")
                    print(f"   {formatted_time}: {float(avg_value):.2f}")
            else:
                print("   No aggregated data available")
                
        except Exception as agg_error:
            print(f"   Aggregation error: {agg_error}")
        
        return True
        
    except Exception as e:
        print(f"❌ TimeSeries analysis failed: {e}")
        return None

def show_key_patterns():
    """Show common key patterns found in the Redis cache"""
    print(f"\n📊 Common Key Patterns Analysis")
    print("=" * 60)
    
    try:
        all_keys = redis_client.keys("*")
        if not all_keys:
            print("No keys found in Redis")
            return
        
        # Group keys by pattern (first part before :)
        patterns = {}
        for key in all_keys:
            if ":" in key:
                pattern = key.split(":")[0]
                if pattern not in patterns:
                    patterns[pattern] = []
                patterns[pattern].append(key)
            else:
                if "no_prefix" not in patterns:
                    patterns["no_prefix"] = []
                patterns["no_prefix"].append(key)
        
        print(f"Found {len(all_keys)} total keys with {len(patterns)} patterns:")
        for pattern, keys in sorted(patterns.items(), key=lambda x: len(x[1]), reverse=True):
            print(f"\n🏷️ {pattern}: {len(keys)} keys")
            # Show sample keys for each pattern
            sample_keys = sorted(keys)[:5]
            for key in sample_keys:
                key_type = redis_client.type(key)
                print(f"   - {key} ({key_type})")
            if len(keys) > 5:
                print(f"   ... and {len(keys) - 5} more")
        
        return patterns
        
    except Exception as e:
        print(f"❌ Error analyzing patterns: {e}")
        return {}

def list_timeseries_keys():
    """List all TimeSeries keys in Redis"""
    print(f"\n📈 All TimeSeries Keys")
    print("=" * 60)
    
    try:
        all_keys = redis_client.keys("*")
        ts_keys = []
        
        print("🔍 Scanning for TimeSeries keys...")
        for key in all_keys:
            try:
                # Check if it's a TimeSeries by trying TS.INFO
                info = redis_client.execute_command("TS.INFO", key)
                ts_keys.append(key)
            except:
                # Not a TimeSeries key
                continue
        
        if not ts_keys:
            print("No TimeSeries keys found in Redis")
            return []
        
        print(f"\n📊 Found {len(ts_keys)} TimeSeries keys:")
        
        # Group by pattern for better organization
        grouped = {}
        for key in ts_keys:
            # Group by first part (e.g., "stock" from "stock:AAPL:close")
            if ":" in key:
                prefix = key.split(":")[0]
                if prefix not in grouped:
                    grouped[prefix] = []
                grouped[prefix].append(key)
            else:
                if "ungrouped" not in grouped:
                    grouped["ungrouped"] = []
                grouped["ungrouped"].append(key)
        
        # Display grouped results
        for group, keys in sorted(grouped.items()):
            print(f"\n🏷️ {group} ({len(keys)} keys):")
            for key in sorted(keys):
                try:
                    # Get the latest timestamp and value
                    latest = redis_client.execute_command("TS.GET", key)
                    if latest:
                        timestamp, value = latest
                        from datetime import datetime
                        dt = datetime.fromtimestamp(timestamp / 1000)
                        time_str = dt.strftime("%m-%d %H:%M")
                        print(f"   📈 {key} (latest: {float(value):.2f} @ {time_str})")
                    else:
                        print(f"   📈 {key} (no data)")
                except:
                    print(f"   📈 {key}")
        
        print(f"\n💡 Usage examples:")
        sample_keys = sorted(ts_keys)[:3]
        for key in sample_keys:
            print(f"   ts {key}")
        
        return ts_keys
        
    except Exception as e:
        print(f"❌ Error listing TimeSeries keys: {e}")
        return []

def interactive_explorer():
    """Interactive Redis cache explorer"""
    print("\n" + "="*80)
    print("🚀 INTERACTIVE REDIS CACHE EXPLORER")
    print("="*80)
    print("Commands:")
    print("  count         - Count total keys")
    print("  group         - Group keys by type and pattern")
    print("  patterns      - Show common key patterns analysis")
    print("  list [pattern] [limit] - List keys (optional pattern and limit)")
    print("  get <key>     - Get value for specific key")
    print("  ts <key> [count] - Get TimeSeries data (default: 20 points)")
    print("  tslist        - List all TimeSeries keys with latest values")
    print("  decode <key>  - Decode embedded/encoded data")
    print("  search <pattern> - Search keys by Redis pattern (* wildcards)")
    print("  contains <text> - Find keys containing text (case-insensitive)")
    print("  help          - Show this help")
    print("  quit/exit     - Exit explorer")
    print("="*80)
    
    while True:
        try:
            command = input("\n🔍 Enter command: ").strip().lower()
            
            if command in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            elif command == 'help':
                print("\nAvailable commands:")
                print("  count, group, patterns, list, get <key>, ts <key> [count], tslist")
                print("  decode <key>, search <pattern>, contains <text>, help, quit")
            elif command == 'count':
                count_keys()
            elif command == 'group':
                group_keys_by_type()
            elif command == 'patterns':
                show_key_patterns()
            elif command.startswith('list'):
                parts = command.split()
                pattern = parts[1] if len(parts) > 1 else "*"
                limit = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 20
                list_all_keys(pattern, limit)
            elif command.startswith('get '):
                key = command[4:].strip()
                if key:
                    get_value_by_key(key)
                else:
                    print("Usage: get <key>")
            elif command.startswith('ts '):
                parts = command[3:].strip().split()
                if parts:
                    ts_key = parts[0]
                    count = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 20
                    get_timeseries_data(ts_key, count)
                else:
                    print("Usage: ts <key> [count]")
            elif command == 'tslist':
                list_timeseries_keys()
            elif command.startswith('decode '):
                key = command[7:].strip()
                if key:
                    decode_embedded_data(key)
                else:
                    print("Usage: decode <key>")
            elif command.startswith('search '):
                pattern = command[7:].strip()
                if pattern:
                    search_keys_by_pattern(pattern)
                else:
                    print("Usage: search <pattern>")
            elif command.startswith('contains '):
                text = command[9:].strip()
                if text:
                    find_keys_containing(text)
                else:
                    print("Usage: contains <text>")
            else:
                print("Unknown command. Type 'help' for available commands.")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

# ---------- Main Execution ----------
if __name__ == "__main__":
    print("🔍 Redis Cache Data Examination Tool")
    print("=" * 50)
    
    try:
        # Test connection
        redis_client.ping()
        print("✅ Connected to Redis successfully")
        
        # Quick overview
        count_keys()
        group_keys_by_type()
        
        # Start interactive explorer
        interactive_explorer()
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("Please check your Redis configuration in .env file")
