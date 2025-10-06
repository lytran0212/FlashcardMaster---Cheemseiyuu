#!/usr/bin/env python3
"""Chi tiết phân tích các entries 目覚め trong term_bank_14.json"""

import json
import re

def analyze_mezame_entries():
    print("🔍 PHÂN TÍCH CHI TIẾT: Entries chứa '目覚め' trong term_bank_14.json")
    print("=" * 70)
    
    # Load data
    with open("JMdict_english_with_examples/term_bank_14.json", 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Find all entries containing 目覚め
    mezame_entries = []
    
    for i, entry in enumerate(data):
        if len(entry) >= 1:
            # Check if any field contains 目覚め
            entry_str = str(entry)
            if "目覚め" in entry_str:
                mezame_entries.append({
                    'index': i,
                    'entry': entry,
                    'kanji': entry[0] if len(entry) > 0 else '',
                    'kana': entry[1] if len(entry) > 1 else '',
                    'pos': entry[2] if len(entry) > 2 else '',
                    'score': entry[4] if len(entry) > 4 else 0,
                    'definitions': entry[5] if len(entry) > 5 else []
                })
    
    print(f"📊 Tổng số entries chứa '目覚め': {len(mezame_entries)}")
    print()
    
    # Categorize entries
    exact_mezame = []      # 目覚め exact
    mezameru_forms = []    # 目覚める, 目覚めた, etc.
    other_forms = []       # other compounds
    
    for item in mezame_entries:
        kanji = item['kanji']
        if kanji == "目覚め":
            exact_mezame.append(item)
        elif "目覚める" in kanji:
            mezameru_forms.append(item)
        else:
            other_forms.append(item)
    
    print("📝 PHÂN LOẠI ENTRIES:")
    print(f"   🎯 Exact '目覚め': {len(exact_mezame)} entries")
    print(f"   🔄 '目覚める' forms: {len(mezameru_forms)} entries")  
    print(f"   📚 Other compounds: {len(other_forms)} entries")
    print()
    
    # Detailed analysis of exact 目覚め entries
    print("🎯 CHI TIẾT EXACT '目覚め' ENTRIES:")
    print("-" * 50)
    
    for i, item in enumerate(exact_mezame):
        print(f"\n📖 Entry {i+1}: Index {item['index']} in file")
        print(f"   Kanji: {item['kanji']}")
        print(f"   Kana: {item['kana']}")
        print(f"   POS: {item['pos']}")
        print(f"   Score: {item['score']}")
        print(f"   Definitions count: {len(item['definitions'])}")
        
        # Show first definition structure
        if item['definitions']:
            first_def = item['definitions'][0]
            print(f"   First definition type: {type(first_def)}")
            if isinstance(first_def, dict):
                print(f"   Definition keys: {list(first_def.keys())}")
                if 'content' in first_def:
                    content = first_def['content']
                    print(f"   Content type: {type(content)}")
                    if isinstance(content, dict):
                        print(f"   Content keys: {list(content.keys())}")
    
    # Analysis of why app might not find these
    print("\n🔍 TẠI SAO APP KHÔNG TÌM THẤY:")
    print("-" * 40)
    
    # Check tokenization issues
    print("1. TOKENIZATION CHECK:")
    test_text = "目覚め"
    print(f"   Search text: '{test_text}'")
    print(f"   Length: {len(test_text)} characters")
    
    # Check if entries would match current search logic
    print("\n2. SEARCH LOGIC CHECK:")
    found_in_search = 0
    
    for item in exact_mezame:
        kanji = item['kanji']
        kana = item['kana']
        
        # Current app logic checks
        if test_text == kanji or test_text == kana:
            found_in_search += 1
            print(f"   ✅ Would match: {kanji} ({kana})")
        elif test_text in kanji or test_text in kana:
            print(f"   🔶 Partial match: {kanji} ({kana})")
        else:
            print(f"   ❌ No match: {kanji} ({kana})")
    
    print(f"\n   📊 Entries that would be found by current search: {found_in_search}/{len(exact_mezame)}")
    
    # Check dictionary loading
    print("\n3. DICTIONARY LOADING CHECK:")
    print("   Checking if term_bank_14.json is being loaded...")
    
    return {
        'total_mezame_entries': len(mezame_entries),
        'exact_mezame': len(exact_mezame),
        'mezameru_forms': len(mezameru_forms),
        'other_forms': len(other_forms),
        'exact_entries': exact_mezame
    }

if __name__ == "__main__":
    results = analyze_mezame_entries()