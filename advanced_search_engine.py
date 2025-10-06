#!/usr/bin/env python3
"""
Advanced Search Engine for Japanese Dictionary
Visual Code-style comprehensive search with multi-level matching
"""

import json
import os
import re
import pickle
import hashlib
import time
from typing import List, Dict, Any, Tuple
from collections import defaultdict
import unicodedata
from datetime import datetime
try:
    from tqdm import tqdm
except ImportError:
    # Fallback if tqdm not available
    def tqdm(iterable, **kwargs):
        return iterable

# Import Enhanced Parser
try:
    from enhanced_jmdict_parser import EnhancedJMdictParser
except ImportError:
    print("⚠️ Enhanced parser not available, using basic extraction")

# Import SudachiPy Segmenter
try:
    from sudachi_segmenter import get_sudachi_segmenter
    SUDACHI_AVAILABLE = True
except ImportError:
    print("⚠️ SudachiPy segmenter not available, using basic segmentation")
    SUDACHI_AVAILABLE = False

class AdvancedJMdictSearch:
    """Advanced search engine with multi-strategy matching"""
    
    def __init__(self):
        self._jmdict_data = []
        self._indices = {
            'kanji_index': defaultdict(list),      # Single kanji -> entries
            'kana_index': defaultdict(list),       # Single kana -> entries  
            'compound_index': defaultdict(list),   # Partial compounds -> entries
            'reading_index': defaultdict(list),    # Readings -> entries
            'exact_index': defaultdict(list),      # Exact lookups -> list of entries
            'substring_index': defaultdict(list),  # Substrings -> entries
        }
        self._loaded = False
        
        # Initialize Enhanced Parser for definition parsing
        try:
            self.enhanced_parser = EnhancedJMdictParser(debug_mode=False)
            print("✅ Enhanced JMdict Parser initialized successfully")
        except:
            self.enhanced_parser = None
            print("⚠️ Enhanced parser not available, using fallback")
        
        # Cache configuration
        self.cache_dir = os.path.join(os.path.expanduser("~"), ".flashcard_cache")
        self.cache_files = {
            'jmdict_data': os.path.join(self.cache_dir, 'jmdict_data.pkl'),
            'indices': os.path.join(self.cache_dir, 'search_indices.pkl'),
            'metadata': os.path.join(self.cache_dir, 'cache_metadata.json')
        }
        self.cache_version = "1.1"  # Updated version for Enhanced Parser integration
    
    def _create_cache_dir(self):
        """Tạo thư mục cache nếu chưa có"""
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def _calculate_source_checksum(self, jmdict_folder):
        """Tính checksum của source files để detect changes"""
        hash_md5 = hashlib.md5()
        
        # Check all term bank files
        for i in range(1, 53):
            filepath = os.path.join(jmdict_folder, f"term_bank_{i}.json")
            if os.path.exists(filepath):
                try:
                    with open(filepath, 'rb') as f:
                        # Read in chunks to handle large files
                        for chunk in iter(lambda: f.read(4096), b""):
                            hash_md5.update(chunk)
                except Exception:
                    continue
        
        return hash_md5.hexdigest()
    
    def is_cache_valid(self, jmdict_folder="JMdict_english_with_examples"):
        """Kiểm tra cache có hợp lệ không"""
        try:
            # Check all cache files exist
            for cache_file in self.cache_files.values():
                if not os.path.exists(cache_file):
                    return False
            
            # Check metadata
            with open(self.cache_files['metadata'], 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            # Version check
            if metadata.get('cache_version') != self.cache_version:
                print("🔄 Cache version outdated")
                return False
            
            # Checksum check (optional - can be slow)
            if metadata.get('source_folder') != jmdict_folder:
                print("🔄 Source folder changed")
                return False
            
            print(f"✅ Valid cache found ({metadata.get('total_entries', 0)} entries)")
            return True
            
        except Exception as e:
            print(f"❌ Cache validation failed: {e}")
            return False
    
    def save_cache(self, jmdict_folder="JMdict_english_with_examples"):
        """Lưu data và indices vào cache"""
        try:
            self._create_cache_dir()
            
            print("💾 Saving dictionary cache...")
            
            # Save data with progress
            with open(self.cache_files['jmdict_data'], 'wb') as f:
                pickle.dump(self._jmdict_data, f, protocol=pickle.HIGHEST_PROTOCOL)
            
            # Save indices
            with open(self.cache_files['indices'], 'wb') as f:
                pickle.dump(self._indices, f, protocol=pickle.HIGHEST_PROTOCOL)
            
            # Save metadata
            metadata = {
                'cache_version': self.cache_version,
                'created_at': datetime.now().isoformat(),
                'source_folder': jmdict_folder,
                'total_entries': len(self._jmdict_data),
                'checksum': self._calculate_source_checksum(jmdict_folder),
                'indices_count': {k: len(v) for k, v in self._indices.items()}
            }
            
            with open(self.cache_files['metadata'], 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            print(f"✅ Cache saved successfully ({len(self._jmdict_data)} entries)")
            return True
            
        except Exception as e:
            print(f"❌ Failed to save cache: {e}")
            return False
    
    def load_from_cache(self):
        """Load data từ cache"""
        try:
            print("📦 Loading dictionary from cache...")
            
            # Load data
            with open(self.cache_files['jmdict_data'], 'rb') as f:
                self._jmdict_data = pickle.load(f)
            
            # Load indices
            with open(self.cache_files['indices'], 'rb') as f:
                self._indices = pickle.load(f)
            
            print(f"✅ Loaded {len(self._jmdict_data)} entries from cache")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load cache: {e}")
            return False
    
    def _clear_cache(self):
        """Xóa cache files"""
        try:
            for cache_file in self.cache_files.values():
                if os.path.exists(cache_file):
                    os.remove(cache_file)
            print("🗑️ Cache cleared")
        except Exception as e:
            print(f"❌ Failed to clear cache: {e}")
        
    def load_dictionary_data(self, jmdict_folder="JMdict_english_with_examples", progress_callback=None):
        """Enhanced loading với cache fallback"""
        if self._loaded:
            return True
        
        # Strategy 1: Load từ cache (0.5-2 seconds)
        if self.is_cache_valid(jmdict_folder):
            if progress_callback:
                progress_callback(30, "Loading from cache...")
            if self.load_from_cache():
                self._loaded = True
                if progress_callback:
                    progress_callback(100, "Cache loaded successfully")
                return True
        
        # Strategy 2: First-time setup (10-30 seconds)
        print("🔄 First-time setup: Building dictionary cache...")
        print("⏱️  This will take 10-30 seconds but only needs to be done once")
        
        if progress_callback:
            progress_callback(10, "Building dictionary cache (first time)...")
            
        if self._build_from_source(jmdict_folder, progress_callback):
            # Save cache for next time
            if progress_callback:
                progress_callback(90, "Saving cache for future use...")
            self.save_cache(jmdict_folder)
            self._loaded = True
            if progress_callback:
                progress_callback(100, "Setup complete!")
            print("🎉 Setup complete! Next time will be much faster!")
            return True
        
        return False
    
    def _build_from_source(self, jmdict_folder, progress_callback=None):
        """Build dictionary from source files với progress bar"""
        if not os.path.exists(jmdict_folder):
            print(f"❌ Dictionary folder not found: {jmdict_folder}")
            return False
        
        # Find available term bank files
        available_files = []
        for i in range(1, 53):
            filepath = os.path.join(jmdict_folder, f"term_bank_{i}.json")
            if os.path.exists(filepath):
                available_files.append((i, filepath))
        
        if not available_files:
            print("❌ No term bank files found")
            return False
        
        print(f"📚 Found {len(available_files)} term bank files")
        
        # Load all term banks với progress tracking
        print("📖 Loading term banks...")
        for idx, (i, filepath) in enumerate(available_files):
            if progress_callback:
                progress = 20 + (idx / len(available_files)) * 40  # 20-60% for loading files
                progress_callback(progress, f"Loading term bank {i} of {len(available_files)}")
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self._jmdict_data.extend(data)
            except Exception as e:
                print(f"\n❌ Error loading {filepath}: {e}")
                continue
        
        if not self._jmdict_data:
            print("❌ No dictionary data loaded")
            return False
        
        print(f"\n✅ Loaded {len(self._jmdict_data)} total entries")
        
        # Build comprehensive indices with progress tracking
        if progress_callback:
            progress_callback(65, "Building search indices...")
        print("🔨 Building search indices...")
        self._build_indices_with_progress(progress_callback)
        
        return True
    
    def _build_indices_with_progress(self, progress_callback=None):
        """Build multiple search indices với progress bar"""
        print("🔨 Building comprehensive search indices...")
        
        total_entries = len(self._jmdict_data)
        
        # Build indices with progress tracking
        for idx, entry in enumerate(self._jmdict_data):
            if progress_callback and idx % 1000 == 0:  # Update every 1000 entries
                progress = 65 + (idx / total_entries) * 20  # 65-85% for building indices
                progress_callback(progress, f"Building indices: {idx}/{total_entries} entries")
                
            if len(entry) < 2:
                continue
                
            kanji = entry[0]
            kana = entry[1]
            
            entry_data = {
                'kanji': kanji,
                'kana': kana,
                'pos': entry[2] if len(entry) > 2 else '',
                'score': entry[4] if len(entry) > 4 else 0,
                'definitions': self._parse_entry_definitions(entry[5]) if len(entry) > 5 else []
            }
            
            # 1. Exact index - support multiple entries per key  
            self._indices['exact_index'][kanji].append(entry_data)
            if kana != kanji:
                self._indices['exact_index'][kana].append(entry_data)
            
            # 2. Single character index
            for char in kanji:
                if self._is_japanese_char(char):
                    self._indices['kanji_index'][char].append(entry_data)
            
            for char in kana:
                if self._is_japanese_char(char):
                    self._indices['kana_index'][char].append(entry_data)
            
            # 3. Compound/substring index (for partial matching)
            self._build_substring_index(kanji, entry_data)
            self._build_substring_index(kana, entry_data)
            
            # 4. Reading variations
            self._build_reading_variations(kanji, kana, entry_data)
        
        if progress_callback:
            progress_callback(85, "Finalizing indices...")
        
        print(f"✅ Built indices for {len(self._jmdict_data)} entries")
    
    def _build_indices(self):
        """Build multiple search indices for fast lookup"""
        print("🔨 Building comprehensive search indices...")
        
        for entry in self._jmdict_data:
            if len(entry) < 2:
                continue
                
            kanji = entry[0]
            kana = entry[1]
            
            entry_data = {
                'kanji': kanji,
                'kana': kana,
                'pos': entry[2] if len(entry) > 2 else '',
                'score': entry[4] if len(entry) > 4 else 0,
                'definitions': self._parse_entry_definitions(entry[5]) if len(entry) > 5 else []
            }
            
            # 1. Exact index - support multiple entries per key
            self._indices['exact_index'][kanji].append(entry_data)
            if kana != kanji:
                self._indices['exact_index'][kana].append(entry_data)
            
            # 2. Single character index
            for char in kanji:
                if self._is_japanese_char(char):
                    self._indices['kanji_index'][char].append(entry_data)
            
            for char in kana:
                if self._is_japanese_char(char):
                    self._indices['kana_index'][char].append(entry_data)
            
            # 3. Compound/substring index (for partial matching)
            self._build_substring_index(kanji, entry_data)
            self._build_substring_index(kana, entry_data)
            
            # 4. Reading variations
            self._build_reading_variations(kanji, kana, entry_data)
    
    def _build_substring_index(self, text, entry_data):
        """Build index for all substrings of length 2+"""
        for length in range(2, min(len(text) + 1, 6)):  # Max 5 chars
            for i in range(len(text) - length + 1):
                substring = text[i:i+length]
                if self._is_meaningful_substring(substring):
                    self._indices['substring_index'][substring].append(entry_data)
    
    def _build_reading_variations(self, kanji, kana, entry_data):
        """Build index for reading variations"""
        # Add hiragana/katakana conversions
        if self._is_katakana(kana):
            hiragana = self._katakana_to_hiragana(kana)
            self._indices['reading_index'][hiragana].append(entry_data)
        elif self._is_hiragana(kana):
            katakana = self._hiragana_to_katakana(kana)
            self._indices['reading_index'][katakana].append(entry_data)
        
        # Add to reading index
        self._indices['reading_index'][kana].append(entry_data)
    
    def comprehensive_search(self, query: str, max_results: int = 50) -> Dict[str, List[Dict]]:
        """Comprehensive search with multiple strategies"""
        if not self._loaded:
            if not self.load_dictionary_data():
                return {'error': 'Failed to load dictionary'}
        
        if not query.strip():
            return {'error': 'Empty query'}
        
        query = query.strip()
        results = {
            'exact_matches': [],
            'prefix_matches': [],
            'substring_matches': [],
            'partial_matches': [],
            'compound_matches': [],
            'total_found': 0,
            'query_analysis': self._analyze_query(query)
        }
        
        seen_entries = set()
        
        # Strategy 1: Exact matches (highest priority)
        exact_results = self._find_exact_matches(query, seen_entries)
        results['exact_matches'] = exact_results
        
        # Strategy 2: Prefix matches
        prefix_results = self._find_prefix_matches(query, seen_entries, max_results // 4)
        results['prefix_matches'] = prefix_results
        
        # Strategy 3: Substring matches (key for "目覚め" -> "目覚める")
        substring_results = self._find_substring_matches(query, seen_entries, max_results // 3)
        results['substring_matches'] = substring_results
        
        # Strategy 4: Partial character matches
        partial_results = self._find_partial_matches(query, seen_entries, max_results // 4)
        results['partial_matches'] = partial_results
        
        # Strategy 5: Compound matches
        compound_results = self._find_compound_matches(query, seen_entries, max_results // 4)
        results['compound_matches'] = compound_results
        
        # Calculate total
        total = (len(exact_results) + len(prefix_results) + len(substring_results) + 
                len(partial_results) + len(compound_results))
        results['total_found'] = total
        
        return results
    
    def _find_exact_matches(self, query: str, seen_entries: set) -> List[Dict]:
        """Find exact matches - with special handling for ambiguous kana"""
        results = []
        
        if query in self._indices['exact_index']:
            entries = self._indices['exact_index'][query]  # Now a list
            
            # Special handling for ambiguous kana forms
            if self._is_ambiguous_kana_form(query, entries):
                print(f"🔍 Detected ambiguous kana form: '{query}' with {len(entries)} possible meanings")
                
                # For ambiguous kana, show all possible interpretations
                for i, entry in enumerate(entries):
                    key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                    if key not in seen_entries:
                        seen_entries.add(key)
                        entry_result = entry.copy()
                        entry_result['match_type'] = 'exact_ambiguous'
                        entry_result['match_score'] = 1000 + (10 - i)  # Slight preference for first entries
                        entry_result['ambiguity_group'] = query  # Mark as part of ambiguous group
                        results.append(entry_result)
            else:
                # Regular exact match handling
                for entry in entries:
                    key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                    if key not in seen_entries:
                        seen_entries.add(key)
                        entry_result = entry.copy()
                        entry_result['match_type'] = 'exact'
                        entry_result['match_score'] = 1000
                        results.append(entry_result)
        
        return results
    
    def _is_ambiguous_kana_form(self, query: str, entries: List[Dict]) -> bool:
        """Detect if a kana form has multiple kanji interpretations (learning valuable)"""
        
        # Must be pure kana
        if not self._is_pure_kana_string(query):
            return False
        
        # Must have multiple entries with different kanji
        if len(entries) < 2:
            return False
        
        # Check if entries have different kanji (not just different POS)
        unique_kanji = set()
        for entry in entries:
            kanji = entry.get('kanji', '')
            if kanji and kanji != query:  # Kanji is different from kana
                unique_kanji.add(kanji)
        
        # If we have 2+ different kanji for the same kana, it's ambiguous
        if len(unique_kanji) >= 2:
            return True
        
        # Special cases: Known ambiguous readings
        known_ambiguous = [
            'かんじ',    # 感じ, 漢字, 監事, 冠辞
            'もの',      # 物, 者, モノ
            'こうえん',  # 公園, 講演, 後援
            'きかい',    # 機会, 機械, 危害
            'しょうかい', # 紹介, 商会, 照会
            'せいかい',  # 正解, 世界, 政界
            'かいしゃ',  # 会社, 海砂
            'がっこう',  # 学校, 学行
        ]
        
        return query in known_ambiguous
    
    def _is_pure_kana_string(self, text: str) -> bool:
        """Check if text is pure hiragana or katakana"""
        if not text:
            return False
        return all(('\u3041' <= char <= '\u3096') or ('\u30a1' <= char <= '\u30f6') for char in text)
    
    def _find_prefix_matches(self, query: str, seen_entries: set, max_results: int) -> List[Dict]:
        """Find entries that start with query"""
        results = []
        
        for key, entries in self._indices['exact_index'].items():
            if len(results) >= max_results:
                break
                
            if (key.startswith(query) and key != query):
                for entry in entries:  # Now iterate through list of entries
                    entry_key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                    if entry_key not in seen_entries:
                        seen_entries.add(entry_key)
                        entry_result = entry.copy()
                        entry_result['match_type'] = 'prefix'
                        entry_result['match_score'] = 800 + len(query) * 10
                        results.append(entry_result)
        
        return sorted(results, key=lambda x: x['match_score'], reverse=True)
    
    def _find_substring_matches(self, query: str, seen_entries: set, max_results: int) -> List[Dict]:
        """Find entries containing query as substring - KEY FOR 目覚め -> 目覚める"""
        results = []
        
        # Direct substring index lookup
        if query in self._indices['substring_index']:
            for entry in self._indices['substring_index'][query]:
                if len(results) >= max_results:
                    break
                    
                entry_key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                if entry_key not in seen_entries:
                    seen_entries.add(entry_key)
                    entry_result = entry.copy()
                    entry_result['match_type'] = 'substring'
                    entry_result['match_score'] = 600 + len(query) * 5
                    results.append(entry_result)
        
        # Fallback: Manual substring search for missed cases
        if len(results) < max_results // 2:
            for key, entries in self._indices['exact_index'].items():
                if len(results) >= max_results:
                    break
                    
                for entry in entries:  # Now iterate through list of entries
                    if (query in entry['kanji'] or query in entry['kana']) and query != key:
                        entry_key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                        if entry_key not in seen_entries:
                            seen_entries.add(entry_key)
                            entry_result = entry.copy()
                            entry_result['match_type'] = 'substring_fallback'
                            entry_result['match_score'] = 550 + len(query) * 5
                            results.append(entry_result)
        
        return sorted(results, key=lambda x: x['match_score'], reverse=True)
    
    def _find_partial_matches(self, query: str, seen_entries: set, max_results: int) -> List[Dict]:
        """Find entries with partial character overlap"""
        results = []
        
        # Single character matching for short queries
        if len(query) <= 2:
            for char in query:
                if char in self._indices['kanji_index']:
                    for entry in self._indices['kanji_index'][char][:max_results // len(query)]:
                        entry_key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                        if entry_key not in seen_entries:
                            seen_entries.add(entry_key)
                            entry_result = entry.copy()
                            entry_result['match_type'] = 'partial_char'
                            entry_result['match_score'] = 300 + entry.get('score', 0) // 1000
                            results.append(entry_result)
        
        return sorted(results, key=lambda x: x['match_score'], reverse=True)[:max_results]
    
    def _find_compound_matches(self, query: str, seen_entries: set, max_results: int) -> List[Dict]:
        """Find compound words containing query parts"""
        results = []
        
        # N-gram based compound matching
        for length in range(2, min(len(query) + 1, 4)):
            for i in range(len(query) - length + 1):
                ngram = query[i:i+length]
                
                if ngram in self._indices['substring_index']:
                    for entry in self._indices['substring_index'][ngram][:max_results//3]:
                        entry_key = f"{entry['kanji']}_{entry['kana']}_{entry['pos']}"
                        if entry_key not in seen_entries:
                            seen_entries.add(entry_key)
                            entry_result = entry.copy()
                            entry_result['match_type'] = 'compound'
                            entry_result['match_score'] = 400 + len(ngram) * 10
                            results.append(entry_result)
        
        return sorted(results, key=lambda x: x['match_score'], reverse=True)[:max_results]
    
    def _analyze_query(self, query: str) -> Dict[str, Any]:
        """Analyze query characteristics"""
        return {
            'length': len(query),
            'has_kanji': bool(re.search(r'[\u4e00-\u9faf]', query)),
            'has_hiragana': bool(re.search(r'[\u3040-\u309f]', query)),
            'has_katakana': bool(re.search(r'[\u30a0-\u30ff]', query)),
            'has_romaji': bool(re.search(r'[a-zA-Z]', query)),
            'script_type': self._detect_primary_script(query)
        }
    
    def _detect_primary_script(self, text: str) -> str:
        """Detect primary script type"""
        if re.search(r'[\u4e00-\u9faf]', text):
            return 'kanji'
        elif re.search(r'[\u3040-\u309f]', text):
            return 'hiragana'
        elif re.search(r'[\u30a0-\u30ff]', text):
            return 'katakana'
        elif re.search(r'[a-zA-Z]', text):
            return 'romaji'
        else:
            return 'unknown'
    
    def _is_japanese_char(self, char: str) -> bool:
        """Check if character is Japanese"""
        return bool(re.match(r'[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9faf]', char))
    
    def _is_meaningful_substring(self, text: str) -> bool:
        """Check if substring is meaningful for indexing"""
        if len(text) < 2:
            return False
        # Add more sophisticated filtering if needed
        return self._is_japanese_char(text[0])
    
    def _is_hiragana(self, text: str) -> bool:
        """Check if text is hiragana"""
        return bool(re.match(r'^[\u3040-\u309f]+$', text))
    
    def _is_katakana(self, text: str) -> bool:
        """Check if text is katakana"""
        return bool(re.match(r'^[\u30a0-\u30ff]+$', text))
    
    def _katakana_to_hiragana(self, text: str) -> str:
        """Convert katakana to hiragana"""
        result = ""
        for char in text:
            if '\u30a0' <= char <= '\u30ff':
                result += chr(ord(char) - 0x60)
            else:
                result += char
        return result
    
    def _hiragana_to_katakana(self, text: str) -> str:
        """Convert hiragana to katakana"""
        result = ""
        for char in text:
            if '\u3040' <= char <= '\u309f':
                result += chr(ord(char) + 0x60)
            else:
                result += char
        return result
    
    def format_results_for_display(self, search_results: Dict) -> List[Dict]:
        """Format results for display in app"""
        formatted_results = []
        
        # Add exact matches first
        for entry in search_results.get('exact_matches', []):
            formatted_results.append(self._format_entry_for_display(entry))
        
        # Add other matches by priority
        for category in ['prefix_matches', 'substring_matches', 'partial_matches', 'compound_matches']:
            for entry in search_results.get(category, []):
                formatted_results.append(self._format_entry_for_display(entry))
        
        return formatted_results
    
    def segment_and_search_nested(self, original_text: str, max_results: int = 300) -> List[Dict]:
        """
        Segment text and create nested results structure:
        - Main entries: từ words từ original text
        - Related results: related matches for each main entry
        """
        if not self._loaded:
            if not self.load_dictionary_data():
                return []
        
        # Advanced morphological segmentation using SudachiPy for accurate Japanese word boundaries
        segments = self._simple_text_segmentation(original_text)
        print(f"🔍 Text segments found: {segments}")
        
        nested_results = []
        
        for segment in segments:
            if len(segment.strip()) < 1:
                continue
                
            # Get main entry (exact match if exists) - pass original text as context
            main_entry = self._find_main_entry_for_segment(segment, original_text)
            
            # Get related results
            related_results = self._find_related_results_for_segment(segment, max_related=10)
            
            if main_entry or related_results:
                nested_entry = {
                    'segment': segment,
                    'main_entry': main_entry,
                    'related_results': related_results,
                    'total_related': len(related_results)
                }
                nested_results.append(nested_entry)
        
        return nested_results
    
    def _simple_text_segmentation(self, text: str) -> List[str]:
        """Advanced text segmentation using SudachiPy with fallback"""
        global SUDACHI_AVAILABLE
        
        if SUDACHI_AVAILABLE:
            try:
                # Use SudachiPy for advanced morphological segmentation with Smart mode
                segmenter = get_sudachi_segmenter(debug_mode=False)
                segments = segmenter.segment_text_for_jmdict(text, max_segments=20, mode="smart")
                
                if segments:  # If SudachiPy produced results
                    return segments
                    
            except Exception as e:
                print(f"⚠️ SudachiPy segmentation failed, using fallback: {e}")
        
        # Fallback to simple regex segmentation
        return self._fallback_regex_segmentation(text)
    
    def _fallback_regex_segmentation(self, text: str) -> List[str]:
        """Enhanced fallback regex-based segmentation with ambiguous kana detection"""
        import re
        
        # Clean text - remove punctuation but keep Japanese characters
        cleaned = re.sub(r'[（）()「」【】\s]+', ' ', text)
        
        segments = []
        
        # Step 1: Extract known ambiguous patterns first (priority)
        ambiguous_patterns = [
            'かんじ', 'もの', 'こうえん', 'きかい', 'しょうかい', 'せいかい', 
            'かいしゃ', 'せんせい', 'がっこう', 'しんぶん', 'でんわ'
        ]
        
        for pattern in ambiguous_patterns:
            if pattern in cleaned.lower():
                segments.append(pattern)
                print(f"🎯 Found ambiguous pattern: {pattern}")
        
        # Step 2: Extract pure kana sequences (2-6 chars) from mixed text
        kana_pattern = r'[\u3040-\u309f]{2,6}'
        for match in re.finditer(kana_pattern, cleaned):
            kana_segment = match.group()
            if len(kana_segment) >= 2 and kana_segment not in segments:
                segments.append(kana_segment)
                print(f"🔤 Found kana sequence: {kana_segment}")
        
        # Step 3: Regular segmentation by delimiters
        parts = re.split(r'[\s\(\)（）。、！？]+', cleaned)
        parts = [p.strip() for p in parts if p.strip()]
        
        for part in parts:
            if len(part) >= 1:
                # Add full part
                segments.append(part)
                
                # Try to break long parts into meaningful segments
                if len(part) >= 4:
                    # Add meaningful subparts
                    for i in range(2, min(len(part), 6)):
                        segments.append(part[:i])
                        if i < len(part):
                            segments.append(part[-i:])
        
        # Step 4: Remove duplicates and prioritize by usefulness
        segments = list(set(segments))
        
        # Sort by priority: ambiguous patterns first, then by length
        def segment_priority(segment):
            if segment in ambiguous_patterns:
                return (1000, len(segment))  # Highest priority for ambiguous
            elif re.match(r'^[\u3040-\u309f]{2,6}$', segment):
                return (900, len(segment))   # High priority for kana sequences
            elif re.match(r'^[\u4e00-\u9faf]+$', segment):
                return (800, len(segment))   # Medium priority for kanji
            else:
                return (len(segment), len(segment))  # Regular priority
        
        segments.sort(key=segment_priority, reverse=True)
        
        return segments[:25]  # Increased limit for better coverage
    
    def _find_main_entry_for_segment(self, segment: str, context: str = "") -> Dict:
        """Find main dictionary entry for a segment with context awareness"""
        # Look for exact match first
        if segment in self._indices['exact_index']:
            entries = self._indices['exact_index'][segment]
            # After multiple entries fix, exact_index contains list of entries
            if isinstance(entries, list) and entries:
                # Combine all multiple entries into one main entry with all definitions
                # Pass context for smart selection
                combined_entry = self._combine_multiple_entries(entries, context)
                main_entry = self._format_entry_for_display(combined_entry)
            else:
                entry = entries  # Fallback for single entry format
                main_entry = self._format_entry_for_display(entry)
            main_entry['match_type'] = 'exact'
            main_entry['match_score'] = 1000
            main_entry['is_main_entry'] = True
            return main_entry
        
        # If no exact match, find best match
        search_results = self.comprehensive_search(segment, max_results=1)
        all_matches = []
        
        for category in ['exact_matches', 'prefix_matches', 'substring_matches', 'partial_matches']:
            all_matches.extend(search_results.get(category, []))
        
        if all_matches:
            best_match = all_matches[0]
            main_entry = self._format_entry_for_display(best_match)
            main_entry['is_main_entry'] = True
            return main_entry
        
        return None
    
    def _find_related_results_for_segment(self, segment: str, max_related: int = 10) -> List[Dict]:
        """Find related results for a segment"""
        search_results = self.comprehensive_search(segment, max_results=max_related * 2)
        related_results = []
        
        # Collect all matches except the exact match (which becomes main entry)
        main_segment_match = None
        if segment in self._indices['exact_index']:
            # Skip exact matches since they're already in main_entry
            main_segment_match = f"{segment}_exact"  # Use segment as identifier
        
        for category in ['prefix_matches', 'substring_matches', 'partial_matches', 'compound_matches']:
            for entry in search_results.get(category, []):
                # Skip exact matches of the main segment since they're in main_entry
                if entry.get('kanji') == segment or entry.get('kana') == segment:
                    continue
                
                formatted_entry = self._format_entry_for_display(entry)
                formatted_entry['is_related'] = True
                related_results.append(formatted_entry)
                
                if len(related_results) >= max_related:
                    break
            
            if len(related_results) >= max_related:
                break
        
        # Sort by score
        related_results.sort(key=lambda x: x['score'], reverse=True)
        return related_results[:max_related]
    
    def _combine_multiple_entries(self, entries: List[Dict], context: str = "") -> Dict:
        """Combine multiple entries with context-aware selection for ambiguous cases"""
        if not entries:
            return {}
        
        # Check if this is an ambiguous case (multiple different kanji for same kana)
        kana_reading = entries[0].get('kana', '')
        unique_kanji = set()
        for entry in entries:
            kanji = entry.get('kanji', '')
            if kanji and kanji != kana_reading:  # Different from kana reading
                unique_kanji.add(kanji)
        
        # If ambiguous and we have context, use advanced selection
        if len(unique_kanji) >= 2 and context:
            print(f"🧠 Applying context analysis for ambiguous '{kana_reading}' with context: '{context[:50]}...'")
            best_entry = self._select_best_entry_for_context(entries, context, kana_reading)
        else:
            # Default behavior: take first entry as base
            best_entry = entries[0].copy()
        
        combined = best_entry.copy()
        
        # Option 3: Prioritize selected entry definitions first
        selected_definitions = best_entry.get('definitions', [])
        if not isinstance(selected_definitions, list):
            selected_definitions = [selected_definitions] if selected_definitions else []
        
        # Collect definitions from other entries (excluding selected) with kanji prefix
        other_definitions_with_prefix = []
        all_pos = []
        
        for entry in entries:
            # Collect POS tags from all entries
            pos = entry.get('pos', '')
            if pos and pos not in all_pos:
                all_pos.append(pos)
            
            # Skip definitions from the selected entry (already added first)
            if entry == best_entry:
                continue
                
            # Add definitions from other entries WITH KANJI PREFIX
            entry_kanji = entry.get('kanji', '')
            entry_definitions = entry.get('definitions', [])
            
            # Process each definition and add kanji prefix
            if isinstance(entry_definitions, list):
                for definition in entry_definitions:
                    if definition and definition.strip():
                        # Add kanji prefix to the definition
                        prefixed_definition = self._add_kanji_prefix_to_definition(definition, entry_kanji)
                        other_definitions_with_prefix.append(prefixed_definition)
            else:
                if entry_definitions and entry_definitions.strip():
                    # Add kanji prefix to single definition
                    prefixed_definition = self._add_kanji_prefix_to_definition(entry_definitions, entry_kanji)
                    other_definitions_with_prefix.append(prefixed_definition)
        
        # Combine with priority: selected definitions first, others with prefix after
        combined['definitions'] = selected_definitions + other_definitions_with_prefix
        combined['pos'] = ', '.join(all_pos) if all_pos else combined.get('pos', '')
        combined['multiple_entries_count'] = len(entries)
        
        total_definitions = len(combined.get('definitions', []))
        print(f"🔗 Combined {len(entries)} entries for '{combined.get('kanji')}' (selected: {best_entry.get('kanji')}): {total_definitions} total definitions")
        
        return combined
    
    def _select_best_entry_for_context(self, entries: List[Dict], context: str, kana_reading: str) -> Dict:
        """Advanced context analysis to select best entry for ambiguous cases"""
        if not entries:
            return {}
        
        # Step 1: Analyze context using SudachiPy if available
        context_analysis = self._analyze_context_around_word(context, kana_reading)
        
        # Step 2: Calculate context scores for each entry
        best_score = -1
        best_entry = entries[0]  # Fallback
        
        for entry in entries:
            kanji = entry.get('kanji', '')
            score = self._calculate_context_score_for_entry(kanji, context_analysis, context)
            
            print(f"   📊 Entry '{kanji}': context score = {score}")
            
            if score > best_score:
                best_score = score
                best_entry = entry
        
        print(f"   ✅ Selected '{best_entry.get('kanji')}' with highest score: {best_score}")
        return best_entry
    
    def _add_kanji_prefix_to_definition(self, definition: str, kanji: str) -> str:
        """Add kanji prefix to definition for ambiguous entries"""
        if not definition or not kanji:
            return definition
        
        # Clean the definition string
        definition = definition.strip()
        
        # Check if definition already starts with an emoji (like 💡, 📝)
        if definition.startswith('💡 '):
            # Replace the existing emoji with kanji prefix
            return f"💡 {kanji}: {definition[2:]}"  # Skip '💡 ' (2 characters including space)
        elif definition.startswith('📝 '):
            # For examples, keep the original format but add kanji context
            return f"📝 [{kanji}] {definition[2:]}"  # Skip '📝 ' (2 characters including space)
        else:
            # For plain text definitions, add kanji prefix with emoji
            return f"💡 {kanji}: {definition}"
    
    def _analyze_context_around_word(self, full_text: str, target_word: str) -> Dict:
        """Analyze context around target word using SudachiPy and keyword detection"""
        context_info = {
            'surrounding_text': '',
            'has_emotion_keywords': False,
            'has_writing_keywords': False,
            'has_grammar_keywords': False,
            'has_business_keywords': False,
            'morphological_tags': [],
            'context_length': len(full_text)
        }
        
        try:
            # Find surrounding context
            word_pos = full_text.find(target_word)
            if word_pos != -1:
                start = max(0, word_pos - 100)
                end = min(len(full_text), word_pos + len(target_word) + 100)
                context_info['surrounding_text'] = full_text[start:end].lower()
            else:
                context_info['surrounding_text'] = full_text.lower()
            
            surrounding = context_info['surrounding_text']
            
            # Keyword-based analysis (robust fallback)
            emotion_keywords = ['気持ち', '感情', '心', '思う', '思い', 'feeling', 'feel', 'emotion', 'sense', '気分', 'きもち', 'かんじょう']
            writing_keywords = ['文字', '書く', '読む', '漢字', '文章', 'character', 'writing', 'text', 'read', 'write', 'もじ', 'かく', 'よむ']
            grammar_keywords = ['文法', '語学', '言語', '語', '冠', 'grammar', 'language', 'linguistic', 'prefix', 'ぶんぽう', 'ごがく']
            business_keywords = ['会社', '仕事', '業務', '商業', 'business', 'company', 'work', 'office', 'かいしゃ', 'しごと']
            
            context_info['has_emotion_keywords'] = any(kw in surrounding for kw in emotion_keywords)
            context_info['has_writing_keywords'] = any(kw in surrounding for kw in writing_keywords)
            context_info['has_grammar_keywords'] = any(kw in surrounding for kw in grammar_keywords)
            context_info['has_business_keywords'] = any(kw in surrounding for kw in business_keywords)
            
            # Try SudachiPy analysis if available
            if SUDACHI_AVAILABLE:
                try:
                    from sudachi_segmenter import SudachiSegmenter
                    segmenter = SudachiSegmenter(debug_mode=False)
                    tokens = segmenter.segment_text_for_jmdict(surrounding, max_segments=20, mode="smart")
                    context_info['morphological_tags'] = tokens[:10]  # Limit to avoid noise
                except Exception as e:
                    pass  # Fallback to keyword analysis
            
        except Exception as e:
            print(f"⚠️ Context analysis error: {e}")
        
        return context_info
    
    def _calculate_context_score_for_entry(self, kanji: str, context_analysis: Dict, raw_context: str) -> int:
        """Calculate context relevance score for a specific kanji entry"""
        # Base frequency scores (common words get higher base scores)
        base_scores = {
            '感じ': 90,   # Very common
            '漢字': 85,   # Common
            '物': 95,     # Very common
            '者': 80,     # Common
            '公園': 70,   # Moderately common
            '講演': 60,   # Less common
            '後援': 40,   # Uncommon
            '機会': 75,   # Common
            '機械': 70,   # Common
            '危害': 30,   # Uncommon
            '紹介': 80,   # Common
            '商会': 45,   # Uncommon
            '照会': 35,   # Uncommon
            '正解': 75,   # Common
            '世界': 95,   # Very common
            '政界': 60,   # Less common
            '会社': 90,   # Very common
            '海砂': 20,   # Very uncommon
            '冠辞': 15,   # Very uncommon (grammar term)
        }
        
        score = base_scores.get(kanji, 50)  # Default score
        
        # Context-specific bonuses
        context_bonuses = {
            '感じ': {
                'has_emotion_keywords': 40,
                'context_patterns': [('思', 20), ('気持', 25), ('心', 20), ('感情', 30)]
            },
            '漢字': {
                'has_writing_keywords': 45,
                'context_patterns': [('文字', 30), ('書', 25), ('読', 25), ('文章', 20)]
            },
            '冠辞': {
                'has_grammar_keywords': 35,
                'context_patterns': [('文法', 40), ('語学', 35), ('言語', 30)]
            },
            '物': {
                'context_patterns': [('もの', 25), ('物体', 20), ('物理', 20)]
            },
            '者': {
                'context_patterns': [('人', 20), ('者', 25), ('専門', 15)]
            },
            '公園': {
                'context_patterns': [('公園', 50), ('公', 15), ('園', 15), ('park', 25)]
            },
            '講演': {
                'context_patterns': [('講演', 50), ('講', 20), ('演', 15), ('話', 15)]
            },
            '機会': {
                'context_patterns': [('機会', 50), ('チャンス', 25), ('機', 15)]
            },
            '機械': {
                'context_patterns': [('機械', 50), ('マシン', 25), ('機', 15), ('械', 15)]
            },
            '会社': {
                'has_business_keywords': 40,
                'context_patterns': [('会社', 50), ('企業', 30), ('company', 35)]
            }
        }
        
        # Apply context bonuses
        if kanji in context_bonuses:
            bonuses = context_bonuses[kanji]
            
            # Keyword-based bonuses
            for condition, bonus in bonuses.items():
                if condition.startswith('has_') and context_analysis.get(condition, False):
                    score += bonus
            
            # Pattern-based bonuses
            if 'context_patterns' in bonuses:
                raw_lower = raw_context.lower()
                for pattern, bonus in bonuses['context_patterns']:
                    if pattern.lower() in raw_lower:
                        score += bonus
        
        # Length penalty for very short contexts (less reliable)
        if context_analysis.get('context_length', 0) < 20:
            score = int(score * 0.8)
        
        # Bonus for longer, more informative contexts
        elif context_analysis.get('context_length', 0) > 100:
            score = int(score * 1.1)
        
        return score
    
    def _format_entry_for_display(self, entry: Dict) -> Dict:
        """Format single entry for app display using Enhanced Parser"""
        # Parse definitions using Enhanced Parser
        definitions = entry.get('definitions', [])
        parsed_definitions = []
        
        for definition in definitions:
            if isinstance(definition, dict):
                # Use Enhanced Parser if available
                if self.enhanced_parser:
                    try:
                        enhanced_results = self.enhanced_parser.parse_definition(definition)
                        if enhanced_results:
                            parsed_definitions.extend(enhanced_results)
                        else:
                            # Fallback to basic extraction if Enhanced Parser returns empty
                            fallback_def = self._extract_definition_text(definition)
                            if fallback_def:
                                parsed_definitions.append(fallback_def)
                    except Exception as e:
                        # Fallback to basic extraction on error
                        fallback_def = self._extract_definition_text(definition)
                        if fallback_def:
                            parsed_definitions.append(fallback_def)
                else:
                    # Use basic extraction if Enhanced Parser not available
                    parsed_def = self._extract_definition_text(definition)
                    if parsed_def:
                        parsed_definitions.append(parsed_def)
            elif isinstance(definition, str):
                parsed_definitions.append(definition)
            else:
                parsed_definitions.append(str(definition))
        
        return {
            'kanji': entry['kanji'],
            'kana': entry['kana'],
            'pos': entry.get('pos', ''),
            'score': entry.get('match_score', entry.get('score', 0)),
            'definitions': parsed_definitions,
            'match_type': entry.get('match_type', 'unknown'),
            'original_score': entry.get('score', 0)
        }
    
    def _extract_definition_text(self, definition: Dict) -> str:
        """Extract readable text from complex definition structure"""
        try:
            if 'content' in definition:
                content = definition['content']
                
                # Handle different content structures
                if isinstance(content, str):
                    return content
                elif isinstance(content, list):
                    # Extract text from list items
                    texts = []
                    for item in content:
                        if isinstance(item, dict) and 'content' in item:
                            if isinstance(item['content'], str):
                                texts.append(item['content'])
                            elif isinstance(item['content'], list):
                                for subitem in item['content']:
                                    if isinstance(subitem, dict) and 'content' in subitem:
                                        if isinstance(subitem['content'], str):
                                            texts.append(subitem['content'])
                        elif isinstance(item, str):
                            texts.append(item)
                    return '; '.join(texts) if texts else ''
                elif isinstance(content, dict):
                    # Recursively extract from nested content
                    return self._extract_definition_text(content)
            
            # Fallback: try to find any string content
            if isinstance(definition, dict):
                for key, value in definition.items():
                    if isinstance(value, str) and len(value) > 0:
                        return value
            
            return str(definition)
        except Exception as e:
            return str(definition)
    
    def _parse_entry_definitions(self, raw_definitions):
        """Parse complex nested definitions into readable text - copied from flashcard_app.py"""
        if not raw_definitions:
            return []
        
        parsed = []
        for def_item in raw_definitions:
            parsed.extend(self._parse_jmdict_definition(def_item))
        return parsed
    
    def _parse_jmdict_definition(self, definition):
        """Enhanced parser với full support cho multiple data structures"""
        if isinstance(definition, str):
            return [definition]
        
        if not isinstance(definition, dict):
            return ["[Unknown format]"]
        
        # Check for structured-content type first
        if definition.get('type') == 'structured-content':
            content = definition.get('content', [])
            if isinstance(content, list):
                return self._parse_content_list(content)
        
        # Check for standard content structure  
        if 'content' not in definition:
            return ["[Unknown format]"]
        
        content = definition['content']
        
        # Handle both list and dict formats
        if isinstance(content, list):
            # Format 1: Existing working format
            return self._parse_content_list(content)
        elif isinstance(content, dict):
            # Format 2: Problematic format - NEW FIX
            return self._parse_content_dict(content)
        else:
            return ["[Complex format]"]
    
    def _parse_content_list(self, content_list):
        """Parse format 1: content is list (existing working format)"""
        results = []
        
        for item in content_list:
            if not isinstance(item, dict):
                continue
                
            data_type = item.get('data', {}).get('content', 'unknown')
            
            if data_type == 'glossary':
                # Extract meanings
                meanings = []
                item_content = item.get('content', {})
                
                if isinstance(item_content, dict):
                    meaning = item_content.get('content', '')
                    if meaning:
                        meanings.append(meaning)
                elif isinstance(item_content, list):
                    for meaning_item in item_content:
                        if isinstance(meaning_item, dict):
                            meaning = meaning_item.get('content', '')
                            if meaning:
                                meanings.append(meaning)
                
                if meanings:
                    results.append(f"💡 {', '.join(meanings)}")
            
            elif data_type == 'examples':
                # Extract examples with improved detection logic
                item_content = item.get('content', [])
                if isinstance(item_content, list):
                    japanese_example = None
                    english_example = None
                    
                    for example in item_content:
                        if isinstance(example, dict):
                            content_text = example.get('content', '')
                            if not content_text:
                                continue
                                
                            style = example.get('style', {})
                            list_style = style.get('listStyleType', '')
                            lang = example.get('lang', '')
                            
                            # Priority: explicit markers
                            if "'🇬🇧 '" in list_style or lang == 'en':
                                english_example = content_text
                            elif "'🇯🇵 '" in list_style:
                                japanese_example = content_text
                            # Fallback: first non-English item
                            elif not japanese_example and lang != 'en':
                                japanese_example = content_text
                    
                    if japanese_example or english_example:
                        example_text = "📝 "
                        if japanese_example:
                            example_text += f"🇯🇵 {japanese_example}"
                        if english_example:
                            if japanese_example:
                                example_text += f"\n     🇬🇧 {english_example}"
                            else:
                                example_text += f"🇬🇧 {english_example}"
                        results.append(example_text)
        
        return results if results else ["[No content parsed]"]
    
    def _parse_content_dict(self, content_dict):
        """Parse format 2: content is dict with comprehensive fallback handling"""
        results = []
        
        # Stage 1: Known patterns (expanded list)
        data_content = content_dict.get('data', {}).get('content', '')
        content_type = content_dict.get('type', '')
        known_patterns = ['glossary', 'examples', 'meaning', 'definition', 
                         'sense', 'gloss', 'translation', 'explanation',
                         'usage', 'note', 'comment']
        
        # Handle structured-content type
        if content_type == 'structured-content':
            # For structured-content, parse the content list directly
            content_list = content_dict.get('content', [])
            if isinstance(content_list, list):
                parsed_results = self._parse_content_list(content_list)
                if parsed_results and parsed_results != ["[No content parsed]"]:
                    results.extend(parsed_results)
        
        elif data_content in known_patterns:
            inner_content = content_dict.get('content', [])
            
            # Handle glossary/meaning/definition patterns
            if data_content in ['glossary', 'meaning', 'definition', 'sense', 'gloss', 'translation', 'explanation']:
                if isinstance(inner_content, list):
                    meanings = []
                    for item in inner_content:
                        if isinstance(item, dict):
                            meaning = item.get('content', '')
                            if meaning and isinstance(meaning, str) and meaning.strip():
                                meanings.append(meaning.strip())
                        elif isinstance(item, str) and item.strip():
                            meanings.append(item.strip())
                    
                    if meanings:
                        results.append(f"💡 {', '.join(meanings)}")
                
                elif isinstance(inner_content, dict):
                    meaning = inner_content.get('content', '')
                    if meaning and isinstance(meaning, str) and meaning.strip():
                        results.append(f"💡 {meaning.strip()}")
                
                elif isinstance(inner_content, str) and inner_content.strip():
                    results.append(f"💡 {inner_content.strip()}")
            
            # Handle examples pattern (with improved detection)
            elif data_content == 'examples':
                if isinstance(inner_content, list):
                    japanese_example = None
                    english_example = None
                    
                    for example in inner_content:
                        if isinstance(example, dict):
                            content_text = example.get('content', '')
                            if not content_text:
                                continue
                                
                            style = example.get('style', {})
                            list_style = style.get('listStyleType', '')
                            lang = example.get('lang', '')
                            
                            # Apply improved detection logic from earlier fix
                            if "'🇬🇧 '" in list_style or lang == 'en':
                                english_example = content_text
                            elif "'🇯🇵 '" in list_style:
                                japanese_example = content_text
                            elif not japanese_example and lang != 'en':
                                japanese_example = content_text
                    
                    if japanese_example or english_example:
                        example_text = "📝 "
                        if japanese_example:
                            example_text += f"🇯🇵 {japanese_example}"
                        if english_example:
                            if japanese_example:
                                example_text += f"\n     🇬🇧 {english_example}"
                            else:
                                example_text += f"🇬🇧 {english_example}"
                        results.append(example_text)
        
        # Stage 2: Generic content extraction
        if not results:
            direct_content = content_dict.get('content')
            if isinstance(direct_content, str) and direct_content.strip():
                results.append(f"💡 {direct_content.strip()}")
            elif isinstance(direct_content, list):
                extracted_texts = self._extract_text_from_list(direct_content)
                if extracted_texts:
                    results.extend(extracted_texts)
        
        # Stage 3: Deep recursive parsing
        if not results:
            all_texts = self._extract_all_text_from_dict(content_dict)
            if all_texts:
                # Filter and format meaningful texts
                meaningful_texts = []
                for text in all_texts[:5]:  # Limit to first 5 meaningful texts
                    if len(text) > 1 and not text.startswith('{'):
                        meaningful_texts.append(text)
                
                if meaningful_texts:
                    results.append(f"💡 {', '.join(meaningful_texts)}")
        
        # Stage 4: Last resort - try to extract ANY text content
        if not results:
            # Try alternative extraction methods
            any_content = self._extract_any_text_content(content_dict)
            if any_content:
                results.append(f"💡 {any_content}")
        
        return results if results else ["[No content parsed from dict format]"]
    
    def _extract_any_text_content(self, data):
        """Last resort: extract any meaningful text from the structure"""
        # Try different possible content fields
        possible_fields = ['content', 'text', 'value', 'meaning', 'definition', 'gloss']
        
        for field in possible_fields:
            if field in data and isinstance(data[field], str) and data[field].strip():
                return data[field].strip()
        
        # Try nested structures
        for key, value in data.items():
            if isinstance(value, dict):
                nested_result = self._extract_any_text_content(value)
                if nested_result:
                    return nested_result
            elif isinstance(value, str) and value.strip() and len(value) > 1:
                # Filter out obvious metadata
                if not value.lower() in ['glossary', 'examples', 'meaning', 'definition', 'li', 'ul', 'ol']:
                    return value.strip()
        
        return None
    
    def _extract_text_from_list(self, content_list):
        """Extract meaningful text from list content"""
        results = []
        meanings = []
        
        for item in content_list:
            if isinstance(item, dict):
                text = item.get('content', '')
                if text and isinstance(text, str) and text.strip():
                    meanings.append(text.strip())
            elif isinstance(item, str) and item.strip():
                meanings.append(item.strip())
        
        if meanings:
            results.append(f"💡 {', '.join(meanings)}")
        
        return results
    
    def _extract_all_text_from_dict(self, data):
        """Extract all meaningful text from any dict structure"""
        texts = []
        
        def recursive_text_extract(obj, depth=0):
            if depth > 5:  # Prevent infinite recursion
                return
                
            if isinstance(obj, str) and obj.strip():
                # Filter out non-meaningful strings
                text = obj.strip()
                if (len(text) > 1 and 
                    not text.startswith('{') and 
                    not text.startswith('[') and
                    not text in ['glossary', 'examples', 'meaning', 'definition'] and
                    len(text) < 200):  # Reasonable length limit
                    texts.append(text)
            elif isinstance(obj, dict):
                for key, value in obj.items():
                    if key == 'content':  # Priority to content fields
                        recursive_text_extract(value, depth + 1)
                    elif key not in ['style', 'data', 'tag']:  # Skip metadata
                        recursive_text_extract(value, depth + 1)
            elif isinstance(obj, list):
                for item in obj:
                    recursive_text_extract(item, depth + 1)
        
        recursive_text_extract(data)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_texts = []
        for text in texts:
            if text not in seen:
                seen.add(text)
                unique_texts.append(text)
        
        return unique_texts[:10]  # Limit to 10 most relevant texts

# Test function
def test_advanced_search():
    """Test the advanced search engine"""
    engine = AdvancedJMdictSearch()
    
    if not engine.load_dictionary_data():
        print("Failed to load dictionary")
        return
    
    # Test với "目覚め"
    print("🧪 Testing advanced search with '目覚め'")
    results = engine.comprehensive_search("目覚め", max_results=20)
    
    print(f"\n📊 SEARCH RESULTS SUMMARY:")
    print(f"Exact matches: {len(results['exact_matches'])}")
    print(f"Prefix matches: {len(results['prefix_matches'])}")
    print(f"Substring matches: {len(results['substring_matches'])}")
    print(f"Partial matches: {len(results['partial_matches'])}")
    print(f"Compound matches: {len(results['compound_matches'])}")
    print(f"Total found: {results['total_found']}")
    
    # Display formatted results
    formatted = engine.format_results_for_display(results)
    print(f"\n📝 FORMATTED RESULTS ({len(formatted)}):")
    for i, entry in enumerate(formatted[:10]):  # Show first 10
        print(f"{i+1:2d}. {entry['kanji']} ({entry['kana']}) - {entry['match_type']} [Score: {entry['score']}]")

if __name__ == "__main__":
    test_advanced_search()