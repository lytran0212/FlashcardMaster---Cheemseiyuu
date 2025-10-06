#!/usr/bin/env python3
import json
import sys
import os

def analyze_data_structure():
    """Phân tích cấu trúc data trong term banks để hiểu vấn đề parsing"""
    
    # Kiểm tra file term_bank_14.json
    term_bank_path = "JMdict_english_with_examples/term_bank_14.json"
    
    if not os.path.exists(term_bank_path):
        print(f"File không tồn tại: {term_bank_path}")
        return
    
    print("🔍 Analyzing JMdict data structure...")
    print("=" * 50)
    
    with open(term_bank_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"📊 Total entries: {len(data):,}")
    
    # Tìm entries của 目覚める
    mezameru_entries = []
    for entry in data:
        if len(entry) >= 2 and '目覚める' in str(entry[0]):
            mezameru_entries.append(entry)
    
    print(f"🎯 Found {len(mezameru_entries)} entries for 目覚める")
    print()
    
    # Phân tích structure chi tiết
    for i, entry in enumerate(mezameru_entries):
        print(f"📝 Entry {i+1}:")
        print(f"   Kanji: {entry[0]}")
        print(f"   Kana: {entry[1]}")
        print(f"   POS: {entry[2]}")
        print(f"   Score: {entry[4]}")
        
        if len(entry) > 5:
            definitions = entry[5]
            print(f"   Definitions count: {len(definitions)}")
            
            for j, definition in enumerate(definitions):
                print(f"   📖 Definition {j+1}:")
                print(f"      Type: {type(definition).__name__}")
                
                if isinstance(definition, dict):
                    if 'content' in definition:
                        content = definition['content']
                        print(f"      Content type: {type(content).__name__}")
                        
                        # Case 1: content is list (current working format)
                        if isinstance(content, list):
                            print(f"      ✅ FORMAT: List with {len(content)} items")
                            for k, item in enumerate(content[:2]):  # Show first 2 items
                                if isinstance(item, dict):
                                    data_type = item.get('data', {}).get('content', 'unknown')
                                    print(f"         Item {k+1}: {data_type}")
                                    if data_type == 'glossary':
                                        item_content = item.get('content', {})
                                        if isinstance(item_content, list):
                                            meanings = [m.get('content', '') for m in item_content if isinstance(m, dict)]
                                            print(f"            Meanings: {meanings[:3]}")  # Show first 3
                        
                        # Case 2: content is dict (problematic format)
                        elif isinstance(content, dict):
                            print(f"      ❌ FORMAT: Dict with keys: {list(content.keys())}")
                            
                            # Analyze nested structure
                            if 'data' in content:
                                data_info = content['data']
                                print(f"         Data: {data_info}")
                            
                            if 'content' in content:
                                inner_content = content['content']
                                print(f"         Inner content type: {type(inner_content).__name__}")
                                
                                if isinstance(inner_content, list):
                                    print(f"         ⚡ RECOVERABLE: List with {len(inner_content)} meanings")
                                    for k, meaning_item in enumerate(inner_content[:3]):  # Show first 3
                                        if isinstance(meaning_item, dict):
                                            meaning = meaning_item.get('content', '')
                                            print(f"            Meaning {k+1}: {meaning}")
                
                print()
        print("-" * 40)
    
    # Analyze general patterns
    print("\n🧪 PATTERN ANALYSIS:")
    total_entries_analyzed = 0
    dict_format_count = 0
    list_format_count = 0
    
    for entry in data[:1000]:  # Analyze first 1000 entries
        if len(entry) > 5:
            definitions = entry[5]
            for definition in definitions:
                if isinstance(definition, dict) and 'content' in definition:
                    total_entries_analyzed += 1
                    content = definition['content']
                    if isinstance(content, dict):
                        dict_format_count += 1
                    elif isinstance(content, list):
                        list_format_count += 1
    
    print(f"📈 Sample Analysis (first 1000 entries):")
    print(f"   Total definitions analyzed: {total_entries_analyzed}")
    print(f"   Dict format (problematic): {dict_format_count} ({dict_format_count/total_entries_analyzed*100:.1f}%)")
    print(f"   List format (working): {list_format_count} ({list_format_count/total_entries_analyzed*100:.1f}%)")
    
    print("\n✅ Analysis complete!")

if __name__ == "__main__":
    analyze_data_structure()