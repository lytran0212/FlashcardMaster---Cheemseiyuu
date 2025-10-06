#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phân tích chi tiết cấu trúc definitions trong JMdict Term Bank
"""

import json
import os

def analyze_definition_structure():
    """Phân tích cấu trúc chi tiết của definitions"""
    
    print("=" * 80)
    print("              PHÂN TÍCH CHI TIẾT CẤU TRÚC DEFINITIONS")
    print("=" * 80)
    
    # Load term_bank_1 for analysis
    with open("JMdict_english_with_examples/term_bank_1.json", 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Find entries with different types of definitions
    examples = {
        'simple_meaning': None,
        'with_examples': None,
        'with_forms': None,
        'with_references': None,
        'multiple_senses': None
    }
    
    print("🔍 TÌM KIẾM CÁC LOẠI DEFINITIONS KHÁC NHAU...")
    
    for i, entry in enumerate(data[:1000]):  # Search first 1000 entries
        if len(entry) < 6:
            continue
            
        kanji = entry[0]
        kana = entry[1] 
        pos = entry[2]
        definitions = entry[5]
        
        if not isinstance(definitions, list) or not definitions:
            continue
            
        # Check for different types
        def_content = definitions[0]
        
        # Simple meaning
        if examples['simple_meaning'] is None and isinstance(def_content, dict):
            if 'type' in def_content and def_content['type'] == 'structured-content':
                content = def_content.get('content', [])
                if isinstance(content, list) and len(content) == 1:
                    examples['simple_meaning'] = (i, kanji, kana, pos, definitions)
        
        # With examples (look for example markers)
        if examples['with_examples'] is None:
            def_str = str(definitions)
            if '🇯🇵' in def_str and '🇬🇧' in def_str:
                examples['with_examples'] = (i, kanji, kana, pos, definitions)
        
        # With forms
        if examples['with_forms'] is None and 'forms' in pos:
            examples['with_forms'] = (i, kanji, kana, pos, definitions)
        
        # With references
        if examples['with_references'] is None:
            def_str = str(definitions)
            if 'see:' in def_str or 'references' in def_str:
                examples['with_references'] = (i, kanji, kana, pos, definitions)
        
        # Multiple senses
        if examples['multiple_senses'] is None and len(definitions) > 1:
            examples['multiple_senses'] = (i, kanji, kana, pos, definitions)
    
    # Analyze each type
    for example_type, example_data in examples.items():
        if example_data is None:
            continue
            
        print(f"\n{'='*60}")
        print(f"📚 LOẠI: {example_type.upper().replace('_', ' ')}")
        print(f"{'='*60}")
        
        idx, kanji, kana, pos, definitions = example_data
        
        print(f"📖 Entry #{idx}: {kanji} ({kana}) - POS: {pos}")
        print(f"📊 Số definitions: {len(definitions)}")
        
        for def_idx, definition in enumerate(definitions[:2]):  # Max 2 definitions
            print(f"\n  📝 DEFINITION {def_idx + 1}:")
            print(f"     Type: {type(definition).__name__}")
            
            if isinstance(definition, dict):
                print(f"     Keys: {list(definition.keys())}")
                
                if 'type' in definition:
                    print(f"     Content Type: {definition['type']}")
                
                if 'content' in definition:
                    content = definition['content']
                    print(f"     Content Structure: {type(content).__name__}")
                    
                    if isinstance(content, list):
                        print(f"     Content Items: {len(content)}")
                        for i, item in enumerate(content[:3]):  # First 3 items
                            print(f"       Item {i+1}: {type(item).__name__}")
                            if isinstance(item, dict):
                                if 'data' in item and 'content' in item['data']:
                                    data_type = item['data']['content']
                                    print(f"         Data Type: {data_type}")
                                if 'content' in item:
                                    if isinstance(item['content'], str):
                                        content_preview = item['content'][:50]
                                        print(f"         Content: {repr(content_preview)}...")
                                    elif isinstance(item['content'], dict) and 'content' in item['content']:
                                        content_preview = str(item['content']['content'])[:50]
                                        print(f"         Content: {repr(content_preview)}...")
                    
                    elif isinstance(content, dict):
                        print(f"     Content Keys: {list(content.keys())}")
                        if 'content' in content:
                            content_preview = str(content['content'])[:100]
                            print(f"     Content Preview: {repr(content_preview)}...")
            
            elif isinstance(definition, str):
                print(f"     Content: {repr(definition[:100])}...")
            
            elif isinstance(definition, list):
                print(f"     List with {len(definition)} items")
                for i, item in enumerate(definition[:2]):
                    print(f"       Item {i+1}: {type(item).__name__} - {repr(str(item)[:50])}...")
    
    print(f"\n{'='*80}")
    print("                    TỔNG KẾT CẤU TRÚC DEFINITIONS")
    print(f"{'='*80}")
    
    print("""
📋 CẤU TRÚC CHÍNH:
   1. Mỗi entry có field[5] là definitions array
   2. Mỗi definition có thể là:
      - dict với 'type': 'structured-content' 
      - string (cho forms/alternative readings)
      - list (cho multiple alternatives)

📖 STRUCTURED-CONTENT FORMAT:
   - 'type': 'structured-content'
   - 'content': array of content items
   
📄 CONTENT ITEMS:
   - Mỗi item có 'data.content' để phân loại:
     * 'glossary': Nghĩa chính
     * 'examples': Ví dụ câu (🇯🇵/🇬🇧)
     * 'references': Cross-references (➡️)
     * 'notes': Ghi chú (📝)
     * 'infoGlossary': Thông tin bổ sung (ℹ️)
     * 'formsTable': Bảng các dạng khác

🎨 STYLING:
   - 'style.listStyleType': Emoji icons (circle, 🇯🇵, 🇬🇧, ➡️, 📝, ℹ️)
   - 'tag': HTML-like tags (ul, li, table, tr, td, a)
   - 'lang': Language markers (en, ja)

🔗 CROSS-REFERENCES:
   - 'href': Links đến từ khác với query format
   - 'refGlosses': Preview nghĩa của từ được reference
""")

if __name__ == "__main__":
    analyze_definition_structure()