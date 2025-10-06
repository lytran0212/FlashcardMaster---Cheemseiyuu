#!/usr/bin/env python3
"""
Cache Management Tool cho FlashCard App
Cho phép user quản lý cache dictionary
"""

import os
import json
from advanced_search_engine import AdvancedJMdictSearch

def show_cache_status():
    """Hiển thị trạng thái cache hiện tại"""
    search_engine = AdvancedJMdictSearch()
    
    print("📊 Cache Status Report")
    print("=" * 40)
    
    # Check if cache exists
    cache_exists = all(os.path.exists(f) for f in search_engine.cache_files.values())
    
    if not cache_exists:
        print("❌ No cache found")
        print("   Cache will be created on first dictionary load")
        return
    
    # Show cache info
    try:
        with open(search_engine.cache_files['metadata'], 'r') as f:
            metadata = json.load(f)
        
        print("✅ Cache found")
        print(f"   📅 Created: {metadata.get('created_at', 'Unknown')}")
        print(f"   📚 Entries: {metadata.get('total_entries', 0):,}")
        print(f"   📁 Location: {search_engine.cache_dir}")
        
        # File sizes
        total_size = 0
        for name, path in search_engine.cache_files.items():
            if os.path.exists(path):
                size = os.path.getsize(path)
                total_size += size
                size_mb = size / (1024 * 1024)
                print(f"   📄 {name}: {size_mb:.1f} MB")
        
        print(f"   💾 Total size: {total_size / (1024 * 1024):.1f} MB")
        
    except Exception as e:
        print(f"❌ Error reading cache metadata: {e}")

def clear_cache():
    """Xóa cache để force rebuild"""
    search_engine = AdvancedJMdictSearch()
    
    print("🗑️  Clearing dictionary cache...")
    
    try:
        search_engine._clear_cache()
        print("✅ Cache cleared successfully")
        print("   Dictionary will be rebuilt on next load")
    except Exception as e:
        print(f"❌ Error clearing cache: {e}")

def rebuild_cache():
    """Force rebuild cache"""
    print("🔄 Rebuilding dictionary cache...")
    print("This will take 10-30 seconds...")
    
    search_engine = AdvancedJMdictSearch()
    
    # Clear old cache first
    search_engine._clear_cache()
    
    # Rebuild
    if search_engine.load_dictionary_data():
        print("✅ Cache rebuilt successfully")
    else:
        print("❌ Failed to rebuild cache")

def main():
    """Main menu"""
    while True:
        print("\n🔧 FlashCard Cache Management")
        print("=" * 35)
        print("1. Show cache status")
        print("2. Clear cache")
        print("3. Rebuild cache")
        print("4. Exit")
        
        choice = input("\nChọn option (1-4): ").strip()
        
        if choice == "1":
            show_cache_status()
        elif choice == "2":
            clear_cache()
        elif choice == "3":
            rebuild_cache()
        elif choice == "4":
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice, please try again")

if __name__ == "__main__":
    main()