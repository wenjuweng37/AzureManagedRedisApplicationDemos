#!/usr/bin/env python3
"""
Verification Script: Check Redis Port Configuration
Verifies that all Python files are using AZURE_REDIS_PORT environment variable
"""

import os
import glob
from pathlib import Path

def check_redis_port_usage():
    """Check all Python files for hardcoded Redis port usage"""
    
    print("🔍 Checking Redis Port Configuration")
    print("=" * 50)
    
    # Get all Python files
    python_files = glob.glob("*.py", recursive=True)
    
    hardcoded_ports = []
    env_var_usage = []
    
    for file_path in python_files:
        if file_path.startswith('.'):  # Skip hidden files
            continue
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
                # Check for hardcoded port 10000
                if 'redis_port = 10000' in content or 'port=10000' in content:
                    # Exclude documentation and template files
                    if not file_path.endswith(('.md', '.template')):
                        hardcoded_ports.append(file_path)
                
                # Check for environment variable usage
                if 'AZURE_REDIS_PORT' in content:
                    env_var_usage.append(file_path)
                    
        except Exception as e:
            print(f"⚠️  Error reading {file_path}: {e}")
    
    # Report results
    print(f"✅ Files using AZURE_REDIS_PORT environment variable: {len(env_var_usage)}")
    for file_path in sorted(env_var_usage):
        print(f"   • {file_path}")
    
    print(f"\n❌ Files with hardcoded port 10000: {len(hardcoded_ports)}")
    for file_path in sorted(hardcoded_ports):
        print(f"   • {file_path}")
    
    # Check .env file
    env_file = ".env"
    if os.path.exists(env_file):
        try:
            with open(env_file, 'r') as f:
                env_content = f.read()
                if 'AZURE_REDIS_PORT=' in env_content:
                    print(f"\n✅ Environment variable configured in {env_file}")
                    # Extract the value
                    for line in env_content.split('\n'):
                        if line.startswith('AZURE_REDIS_PORT='):
                            port_value = line.split('=')[1].strip().strip('"')
                            print(f"   📍 AZURE_REDIS_PORT={port_value}")
                else:
                    print(f"\n❌ AZURE_REDIS_PORT not found in {env_file}")
        except Exception as e:
            print(f"⚠️  Error reading {env_file}: {e}")
    else:
        print(f"\n⚠️  {env_file} file not found")
    
    # Summary
    print(f"\n📊 Summary:")
    print(f"   • Environment variable usage: {len(env_var_usage)} files ✅")
    print(f"   • Hardcoded port usage: {len(hardcoded_ports)} files {'✅' if len(hardcoded_ports) == 0 else '❌'}")
    
    if len(hardcoded_ports) == 0:
        print(f"\n🎉 SUCCESS: All Python files are using the AZURE_REDIS_PORT environment variable!")
    else:
        print(f"\n🔧 ACTION NEEDED: Update the files listed above to use environment variable")
        print(f"   Replace: redis_port = 10000")
        print(f"   With: redis_port = int(os.getenv('AZURE_REDIS_PORT', '10000'))")

def test_environment_variable():
    """Test the environment variable value"""
    print(f"\n🧪 Testing Environment Variable")
    print("=" * 50)
    
    try:
        from dotenv import load_dotenv
        load_dotenv(override=True)
        
        redis_port = os.getenv("AZURE_REDIS_PORT")
        if redis_port:
            try:
                port_int = int(redis_port)
                print(f"✅ AZURE_REDIS_PORT = {port_int}")
                
                if port_int == 10000:
                    print("   📍 Using standard Azure Managed Redis port")
                else:
                    print(f"   📍 Using custom port: {port_int}")
                    
            except ValueError:
                print(f"❌ Invalid port value: {redis_port} (must be numeric)")
        else:
            print("❌ AZURE_REDIS_PORT not set in environment")
            print("   Add to .env file: AZURE_REDIS_PORT=10000")
            
    except ImportError:
        print("⚠️  python-dotenv not installed, checking os.environ directly")
        redis_port = os.environ.get("AZURE_REDIS_PORT")
        if redis_port:
            print(f"✅ AZURE_REDIS_PORT = {redis_port}")
        else:
            print("❌ AZURE_REDIS_PORT not set in environment")

if __name__ == "__main__":
    check_redis_port_usage()
    test_environment_variable()