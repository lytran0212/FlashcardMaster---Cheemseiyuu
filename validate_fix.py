#!/usr/bin/env python3
"""
Validate that the parsing fix works correctly
Test the specific 師匠 case that was problematic
"""

import json
from enhanced_jmdict_parser import EnhancedJMdictParser

def main():
    print("🧪 VALIDATING PARSING FIX")
    print("=" * 50)
    
    # Initialize parser
    parser = EnhancedJMdictParser(debug_mode=True)
    print("✅ Enhanced parser initialized\n")
    
    # Load term_bank_8.json to find 師匠 entries
    print("📚 Loading term_bank_8.json...")
    with open('JMdict_english_with_examples/term_bank_8.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"✅ Loaded {len(data)} entries\n")
    
    # Find 師匠 entries
    shishou_entries = []
    for i, entry in enumerate(data):
        if entry[0] == '師匠':
            shishou_entries.append((i, entry))
    
    print(f"🎯 Found {len(shishou_entries)} entries for 師匠")
    print("-" * 30)
    
    # Test each 師匠 entry
    for entry_idx, (idx, entry) in enumerate(shishou_entries, 1):
        print(f"\n📖 師匠 Entry #{entry_idx} (index {idx}):")
        print(f"   Kanji: {entry[0]}")
        print(f"   Kana: {entry[1]}")
        print(f"   POS: {entry[2]}")
        print(f"   Definitions count: {len(entry[5])}")
        
        # Test each definition
        all_meanings = []
        for def_idx, definition in enumerate(entry[5]):
            print(f"\n   🔍 Definition {def_idx + 1}:")
            print(f"   Raw: {json.dumps(definition, ensure_ascii=False)[:100]}...")
            
            # Parse with enhanced parser
            try:
                results = parser.parse_definition(definition)
                all_meanings.extend(results)
                
                print(f"   ✅ Parsed results ({len(results)}):")
                for i, result in enumerate(results, 1):
                    print(f"      {i}. {result}")
                    
            except Exception as e:
                print(f"   ❌ Error: {e}")
        
        print(f"\n   📋 TOTAL MEANINGS FOR THIS ENTRY: {len(all_meanings)}")
        if all_meanings:
            print("   🎯 All meanings found:")
            for i, meaning in enumerate(all_meanings, 1):
                print(f"      {i}. {meaning}")
        else:
            print("   ❌ No meanings found!")
    
    # Summary
    print(f"\n{'='*50}")
    print("📊 VALIDATION SUMMARY")
    print(f"{'='*50}")
    
    # Get parser statistics
    stats = parser.get_parsing_stats()
    print(f"🎯 Pattern usage statistics:")
    for pattern, count in sorted(stats.items(), key=lambda x: x[1], reverse=True):
        print(f"   {pattern}: {count} times")
    
    print(f"\n✅ Validation completed!")
    print(f"🎯 Key test: 師匠 should now show 'master, teacher' and 'stable master' meanings")

if __name__ == "__main__":
    main()