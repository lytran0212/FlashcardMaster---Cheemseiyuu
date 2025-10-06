#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hiển thị examples cụ thể từ JMdict Term Bank
"""

import json

def show_specific_examples():
    """Hiển thị các ví dụ cụ thể từ term bank"""
    
    print("=" * 90)
    print("                    CÁC VÍ DỤ CỤ THỂ TỪ JMDICT TERM BANK")
    print("=" * 90)
    
    # Load data
    with open("JMdict_english_with_examples/term_bank_1.json", 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Find specific interesting entries
    interesting_entries = []
    
    for i, entry in enumerate(data):
        if len(entry) < 6:
            continue
            
        kanji = entry[0]
        kana = entry[1]
        pos = entry[2] 
        score = entry[4]
        definitions = entry[5]
        term_tags = entry[7] if len(entry) > 7 else ""
        
        # Look for entries with examples and high popularity
        def_str = str(definitions)
        if ('🇯🇵' in def_str and '🇬🇧' in def_str) or 'examples' in def_str:
            interesting_entries.append((i, entry))
            if len(interesting_entries) >= 5:  # Get 5 examples
                break
    
    # Display examples
    for idx, (entry_idx, entry) in enumerate(interesting_entries):
        kanji = entry[0]
        kana = entry[1] 
        pos = entry[2]
        score = entry[4]
        definitions = entry[5]
        sequence = entry[6]
        term_tags = entry[7] if len(entry) > 7 else ""
        
        print(f"\n{'🔸' * 60}")
        print(f"📚 VÍ DỤ {idx + 1}: {kanji} ({kana})")
        print(f"{'🔸' * 60}")
        print(f"Part of Speech: {pos}")
        print(f"Popularity Score: {score}")
        print(f"Sequence ID: {sequence}")
        print(f"Term Tags: {term_tags}")
        
        print(f"\n📖 RAW ENTRY STRUCTURE:")
        print(f"[")
        for i, field in enumerate(entry):
            if i == 5:  # definitions field
                print(f"  {i}: [definitions - {len(field)} items],")
            else:
                print(f"  {i}: {repr(field)},")
        print(f"]")
        
        # Parse definitions
        print(f"\n📝 PARSED DEFINITIONS:")
        for def_idx, definition in enumerate(definitions):
            print(f"\n  Definition {def_idx + 1}:")
            
            if isinstance(definition, dict) and 'content' in definition:
                content = definition['content']
                
                if isinstance(content, list):
                    for content_idx, content_item in enumerate(content):
                        if isinstance(content_item, dict):
                            data_type = content_item.get('data', {}).get('content', 'unknown')
                            print(f"    📋 Section {content_idx + 1} - Type: {data_type}")
                            
                            # Extract content based on type
                            if data_type == 'glossary':
                                item_content = content_item.get('content', {})
                                if isinstance(item_content, dict):
                                    text = item_content.get('content', '')
                                    print(f"       💡 Meaning: {text}")
                                elif isinstance(item_content, list):
                                    for meaning in item_content:
                                        if isinstance(meaning, dict):
                                            text = meaning.get('content', '')
                                            print(f"       💡 Meaning: {text}")
                            
                            elif data_type == 'examples':
                                item_content = content_item.get('content', [])
                                if isinstance(item_content, list):
                                    japanese_example = None
                                    english_example = None
                                    
                                    for example in item_content:
                                        if isinstance(example, dict):
                                            content_text = example.get('content', '')
                                            lang = example.get('lang', '')
                                            style = example.get('style', {})
                                            list_style = style.get('listStyleType', '')
                                            
                                            if "'🇯🇵 '" in list_style:
                                                japanese_example = content_text
                                            elif "'🇬🇧 '" in list_style:
                                                english_example = content_text
                                    
                                    if japanese_example:
                                        print(f"       🇯🇵 Japanese: {japanese_example}")
                                    if english_example:
                                        print(f"       🇬🇧 English: {english_example}")
                            
                            elif data_type == 'references':
                                item_content = content_item.get('content', [])
                                if isinstance(item_content, list):
                                    ref_text = ""
                                    for ref_item in item_content:
                                        if isinstance(ref_item, str):
                                            ref_text += ref_item
                                        elif isinstance(ref_item, dict):
                                            ref_content = ref_item.get('content', '')
                                            href = ref_item.get('href', '')
                                            if href:
                                                ref_text += f"[{ref_content}]"
                                            else:
                                                ref_text += ref_content
                                    print(f"       ➡️  Reference: {ref_text}")
                            
                            elif data_type == 'notes':
                                item_content = content_item.get('content', {})
                                if isinstance(item_content, dict):
                                    note_text = item_content.get('content', '')
                                    print(f"       📝 Note: {note_text}")
                
                elif isinstance(content, dict):
                    # Handle table format (forms)
                    if content.get('tag') == 'table':
                        print(f"    📊 Forms Table:")
                        table_content = content.get('content', [])
                        for row in table_content:
                            if isinstance(row, dict) and row.get('tag') == 'tr':
                                row_content = row.get('content', [])
                                row_text = []
                                for cell in row_content:
                                    if isinstance(cell, dict):
                                        cell_content = cell.get('content', '')
                                        row_text.append(str(cell_content))
                                print(f"       {' | '.join(row_text)}")
            
            elif isinstance(definition, str):
                print(f"    📄 Simple form: {definition}")
    
    print(f"\n{'=' * 90}")
    print("                              SUMMARY")
    print(f"{'=' * 90}")
    print("""
📊 TERM BANK ENTRY FORMAT: [kanji, kana, pos, rules, score, definitions, sequence, tags]

📖 DEFINITIONS CÓ THỂ CHỨA:
   • glossary: Nghĩa chính của từ
   • examples: Ví dụ câu tiếng Nhật + bản dịch tiếng Anh  
   • references: Cross-reference đến từ liên quan
   • notes: Ghi chú về cách sử dụng
   • forms: Bảng các dạng thay thế/biến thể
   
🎯 ĐIỂM QUAN TRỌNG:
   • Popularity Score: Số càng cao = từ càng phổ biến
   • Term Tags: ⭐ = high priority, spec = specialized term
   • Sequence ID: Unique identifier cho mỗi từ
   • Structured Content: Rich format với styling và cross-links
""")

if __name__ == "__main__":
    show_specific_examples()