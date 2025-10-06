#!/usr/bin/env python3
"""Deep analysis để tìm hiểu tại sao không có exact 目覚め entries"""

import json
import re

def deep_analyze():
    print("🔬 DEEP ANALYSIS: Tại sao không tìm thấy exact '目覚め' entries")
    print("=" * 65)
    
    with open("JMdict_english_with_examples/term_bank_14.json", 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Pattern analysis
    mezame_patterns = set()
    related_entries = []
    
    for i, entry in enumerate(data):
        if len(entry) >= 1:
            kanji = str(entry[0])
            if "目覚め" in kanji:
                mezame_patterns.add(kanji)
                related_entries.append({
                    'index': i,
                    'kanji': kanji,
                    'kana': entry[1] if len(entry) > 1 else '',
                    'full_entry': entry
                })
    
    print("📊 TẤT CẢ CÁC PATTERNS CHỨA '目覚め':")
    for pattern in sorted(mezame_patterns):
        print(f"   📝 {pattern}")
    
    print(f"\n💡 INSIGHT: Tất cả entries đều là ĐỘNG TỪ (目覚める)")
    print("   Không có DANH TỪ (目覚め) standalone trong dictionary!")
    
    # Check search logic in app
    print("\n🔍 KIỂM TRA LOGIC SEARCH TRONG APP:")
    print("-" * 40)
    
    # Load current search function
    try:
        with open("flashcard_app.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if app loads term_bank_14
        if "term_bank_14" in content:
            print("✅ App references term_bank_14.json")
        else:
            print("❌ App KHÔNG load term_bank_14.json")
            
        # Check loading pattern
        term_bank_pattern = r'term_bank_\d+\.json'
        matches = re.findall(term_bank_pattern, content)
        if matches:
            print(f"📁 App loads: {set(matches)}")
        else:
            print("❌ Không tìm thấy pattern load term bank files")
            
    except Exception as e:
        print(f"❌ Error reading flashcard_app.py: {e}")
    
    # Analyze what app should find for "目覚め" search
    print("\n🎯 KHI SEARCH '目覚め', APP NÊN TÌM:")
    print("-" * 35)
    
    search_term = "目覚め"
    potential_matches = []
    
    for item in related_entries:
        kanji = item['kanji']
        kana = item['kana']
        
        # Exact match (unlikely)
        if kanji == search_term or kana == search_term:
            potential_matches.append(f"✅ Exact: {kanji} ({kana})")
        
        # Partial match (should find)
        elif search_term in kanji or search_term in kana:
            potential_matches.append(f"🔶 Partial: {kanji} ({kana})")
    
    if potential_matches:
        for match in potential_matches:
            print(f"   {match}")
    else:
        print("   ❌ KHÔNG CÓ MATCHES - Đây là vấn đề!")
    
    # Check tokenization approach
    print(f"\n🧩 TOKENIZATION ANALYSIS:")
    print("-" * 25)
    
    # What tokens would be generated for "目覚め"
    print("Khi user nhập '目覚め', app sẽ:")
    print("1. Tokenize thành từng character hoặc n-grams")
    print("2. Tìm entries có chứa các tokens này")
    print("3. Score based on match quality")
    
    # Check if this explains the issue
    print(f"\n🔍 POTENTIAL ROOT CAUSES:")
    print("-" * 25)
    print("1. ❓ App có load term_bank_14.json không?")
    print("2. ❓ Tokenizer có split '目覚め' correctly không?") 
    print("3. ❓ Search logic có check partial matches không?")
    print("4. ❓ N-gram extraction có generate '目覚め' substring không?")
    
    return {
        'patterns_found': list(mezame_patterns),
        'total_related': len(related_entries),
        'related_entries': related_entries
    }

if __name__ == "__main__":
    results = deep_analyze()