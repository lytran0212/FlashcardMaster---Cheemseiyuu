#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phân tích cấu trúc dữ liệu JMdict Term Bank
"""

import json
import os

def analyze_term_bank_structure():
    """Phân tích cấu trúc chi tiết của term bank files"""
    
    jmdict_folder = "JMdict_english_with_examples"
    
    print("=" * 60)
    print("          PHÂN TÍCH CẤU TRÚC JMDICT TERM BANK")
    print("=" * 60)
    
    # Analyze index.json first
    print("\n📄 INDEX.JSON:")
    print("-" * 30)
    try:
        with open(os.path.join(jmdict_folder, "index.json"), 'r', encoding='utf-8') as f:
            index_data = json.load(f)
            for key, value in index_data.items():
                print(f"  {key}: {value}")
    except Exception as e:
        print(f"  Lỗi đọc index.json: {e}")
    
    # Analyze term banks
    for i in range(1, 6):
        filename = f"term_bank_{i}.json"
        filepath = os.path.join(jmdict_folder, filename)
        
        print(f"\n📚 {filename.upper()}:")
        print("-" * 30)
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            print(f"  Tổng số entries: {len(data):,}")
            
            # Phân tích cấu trúc entry đầu tiên
            if data:
                first_entry = data[0]
                print(f"  Số fields mỗi entry: {len(first_entry)}")
                print("\n  📝 CẤU TRÚC ENTRY:")
                
                # Field analysis
                fields = [
                    ("Field 0", "Kanji/Term", first_entry[0] if len(first_entry) > 0 else "N/A"),
                    ("Field 1", "Kana/Reading", first_entry[1] if len(first_entry) > 1 else "N/A"),
                    ("Field 2", "Part of Speech Tags", first_entry[2] if len(first_entry) > 2 else "N/A"),
                    ("Field 3", "Rules/Inflection", first_entry[3] if len(first_entry) > 3 else "N/A"),
                    ("Field 4", "Popularity Score", first_entry[4] if len(first_entry) > 4 else "N/A"),
                    ("Field 5", "Definitions", f"{type(first_entry[5]).__name__} với {len(first_entry[5]) if isinstance(first_entry[5], list) else 0} items" if len(first_entry) > 5 else "N/A"),
                    ("Field 6", "Sequence ID", first_entry[6] if len(first_entry) > 6 else "N/A"),
                    ("Field 7", "Term Tags", first_entry[7] if len(first_entry) > 7 else "N/A"),
                ]
                
                for field_num, field_name, field_value in fields:
                    print(f"    {field_num} - {field_name}: {repr(field_value)}")
            
            # Analyze definitions structure
            if data and len(data[0]) > 5:
                definitions = data[0][5]
                print(f"\n  📖 CẤU TRÚC DEFINITIONS:")
                if isinstance(definitions, list) and definitions:
                    def_item = definitions[0]
                    print(f"    Type: {type(def_item).__name__}")
                    if isinstance(def_item, dict):
                        print(f"    Keys: {list(def_item.keys())}")
                        if 'content' in def_item:
                            print(f"    Content type: {type(def_item['content']).__name__}")
                        if 'type' in def_item:
                            print(f"    Definition type: {def_item['type']}")
            
            # Sample a few more entries for variety
            print(f"\n  📊 MẪU ENTRIES:")
            sample_indices = [0, len(data)//4, len(data)//2, len(data)-1] if len(data) > 3 else [0]
            for idx in sample_indices[:3]:  # Chỉ lấy 3 mẫu
                if idx < len(data):
                    entry = data[idx]
                    kanji = entry[0] if len(entry) > 0 else ""
                    kana = entry[1] if len(entry) > 1 else ""
                    score = entry[4] if len(entry) > 4 else 0
                    print(f"    Entry {idx}: {kanji} ({kana}) - Score: {score}")
                    
        except Exception as e:
            print(f"  Lỗi đọc {filename}: {e}")
    
    # Analyze tag_bank
    print(f"\n🏷️  TAG_BANK_1.JSON:")
    print("-" * 30)
    try:
        with open(os.path.join(jmdict_folder, "tag_bank_1.json"), 'r', encoding='utf-8') as f:
            tag_data = json.load(f)
            
        print(f"  Tổng số tags: {len(tag_data):,}")
        print(f"  📝 CẤU TRÚC TAG:")
        if tag_data:
            tag_entry = tag_data[0]
            print(f"    Số fields mỗi tag: {len(tag_entry)}")
            tag_fields = [
                ("Field 0", "Tag Name", tag_entry[0] if len(tag_entry) > 0 else "N/A"),
                ("Field 1", "Category", tag_entry[1] if len(tag_entry) > 1 else "N/A"),
                ("Field 2", "Sort Order", tag_entry[2] if len(tag_entry) > 2 else "N/A"),
                ("Field 3", "Description", tag_entry[3] if len(tag_entry) > 3 else "N/A"),
                ("Field 4", "Popularity", tag_entry[4] if len(tag_entry) > 4 else "N/A"),
            ]
            
            for field_num, field_name, field_value in tag_fields:
                print(f"      {field_num} - {field_name}: {repr(field_value)}")
        
        # Sample tags by category
        categories = {}
        for tag_entry in tag_data[:100]:  # Chỉ lấy 100 đầu để phân loại
            if len(tag_entry) > 1:
                category = tag_entry[1] if tag_entry[1] else "empty"
                if category not in categories:
                    categories[category] = []
                categories[category].append(tag_entry[0])
        
        print(f"\n  📊 PHÂN LOẠI TAGS:")
        for category, tags in list(categories.items())[:5]:  # Top 5 categories
            print(f"    {category}: {len(tags)} tags (e.g., {', '.join(tags[:3])})")
            
    except Exception as e:
        print(f"  Lỗi đọc tag_bank_1.json: {e}")
    
    print("\n" + "=" * 60)
    print("               TỔNG KẾT PHÂN TÍCH")
    print("=" * 60)
    
    # Calculate total entries across all term banks
    total_entries = 0
    for i in range(1, 6):
        filename = f"term_bank_{i}.json"
        filepath = os.path.join(jmdict_folder, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                total_entries += len(data)
        except:
            pass
    
    print(f"📊 Tổng số entries trong tất cả term banks: {total_entries:,}")
    print(f"📄 Format: Yomitan Dictionary Format v3")
    print(f"📅 Phiên bản: JMdict 2025-07-28")
    print(f"🎯 Mục đích: Japanese-English Dictionary với examples")

if __name__ == "__main__":
    analyze_term_bank_structure()