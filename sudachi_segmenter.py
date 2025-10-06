#!/usr/bin/env python3
"""
SudachiPy-based Text Segmenter for JMdict Lookup
Replaces the simple regex-based segmentation with morphological analysis
"""

from sudachipy import tokenizer
from sudachipy import dictionary
from typing import List, Dict, Tuple
import re

class SudachiSegmenter:
    """Advanced Japanese text segmenter using SudachiPy"""
    
    def __init__(self, debug_mode=False):
        self.debug_mode = debug_mode
        self.tokenizer_obj = None
        self._initialize_sudachi()
        
        # POS tags that are useful for dictionary lookup
        self.useful_pos_patterns = [
            '名詞',  # Nouns
            '動詞',  # Verbs  
            '形容詞',  # Adjectives
            '副詞',  # Adverbs
            '連体詞',  # Adnominal adjectives
            '感動詞',  # Interjections
        ]
        
        # POS tags to filter out
        self.filter_pos_patterns = [
            '助詞',  # Particles
            '助動詞',  # Auxiliary verbs (some cases)
            '記号',  # Symbols
            '補助記号',  # Auxiliary symbols
        ]
    
    def _initialize_sudachi(self):
        """Initialize SudachiPy tokenizer"""
        try:
            # Create tokenizer with default dictionary
            self.tokenizer_obj = dictionary.Dictionary().create()
            if self.debug_mode:
                print("✅ SudachiPy initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize SudachiPy: {e}")
            self.tokenizer_obj = None
    
    def segment_text_for_jmdict(self, text: str, max_segments: int = 20, mode: str = "smart") -> List[str]:
        """
        Main segmentation with multiple modes
        mode: "pure", "smart", "legacy"
        """
        if mode == "pure":
            return self.segment_text_only(text, max_segments)
        elif mode == "smart":
            return self.segment_with_smart_normalization(text, max_segments)
        else:
            return self._legacy_segment_text_for_jmdict(text, max_segments)
    
    def segment_text_only(self, text: str, max_segments: int = 20) -> List[str]:
        """Pure segmentation - chỉ tách từ, không normalize"""
        if not self.tokenizer_obj:
            if self.debug_mode:
                print("⚠️ SudachiPy not available, falling back to simple segmentation")
            return self._fallback_segmentation(text, max_segments)
        
        try:
            cleaned_text = self._clean_input_text(text)
            if not cleaned_text.strip():
                return []
            
            segments = set()
            
            # Tokenize với các modes
            for mode in [tokenizer.Tokenizer.SplitMode.A, 
                         tokenizer.Tokenizer.SplitMode.B, 
                         tokenizer.Tokenizer.SplitMode.C]:
                tokens = self.tokenizer_obj.tokenize(cleaned_text, mode)
                
                for token in tokens:
                    surface_form = token.surface()  # CHỈ LẤY SURFACE FORM
                    pos = token.part_of_speech()[0] if token.part_of_speech() else ""
                    
                    # Filter chỉ dựa trên POS và surface form
                    if self._is_useful_token_for_pure_segmentation(surface_form, pos):
                        segments.add(surface_form)  # KHÔNG BAO GIỜ DÙNG NORMALIZED
            
            # Rank theo surface form characteristics
            final_segments = list(segments)
            final_segments = self._rank_surface_forms(final_segments)
            
            # Preserve compound interjections
            final_segments = self._preserve_compound_interjections(cleaned_text, final_segments)
            
            if self.debug_mode:
                print(f"🔍 Pure segments found: {final_segments[:max_segments]}")
            
            return final_segments[:max_segments]
            
        except Exception as e:
            if self.debug_mode:
                print(f"❌ Pure segmentation failed: {e}")
            return self._fallback_segmentation(text, max_segments)
    
    def segment_with_smart_normalization(self, text: str, max_segments: int = 20) -> List[str]:
        """Smart normalization - chỉ normalize khi chắc chắn là inflected forms"""
        if not self.tokenizer_obj:
            if self.debug_mode:
                print("⚠️ SudachiPy not available, falling back to simple segmentation")
            return self._fallback_segmentation(text, max_segments)
        
        try:
            cleaned_text = self._clean_input_text(text)
            if not cleaned_text.strip():
                return []
            
            segments = set()
            
            for mode in [tokenizer.Tokenizer.SplitMode.A, 
                         tokenizer.Tokenizer.SplitMode.B]:
                tokens = self.tokenizer_obj.tokenize(cleaned_text, mode)
                
                for token in tokens:
                    surface_form = token.surface()
                    normalized_form = token.normalized_form()
                    pos_list = token.part_of_speech()
                    pos = pos_list[0] if pos_list else ""
                    
                    if self._is_useful_token(normalized_form, surface_form, pos):
                        # KEY LOGIC: Chỉ normalize khi chắc chắn
                        final_form = self._make_normalization_decision(surface_form, normalized_form, pos_list)
                        segments.add(final_form)
            
            final_segments = list(segments)
            final_segments = self._rank_segments_by_relevance(final_segments)
            
            # Preserve compound interjections  
            final_segments = self._preserve_compound_interjections(cleaned_text, final_segments)
            
            if self.debug_mode:
                print(f"🔍 Smart segments found: {final_segments[:max_segments]}")
            
            return final_segments[:max_segments]
            
        except Exception as e:
            if self.debug_mode:
                print(f"❌ Smart segmentation failed: {e}")
            return self._fallback_segmentation(text, max_segments)
    
    def _legacy_segment_text_for_jmdict(self, text: str, max_segments: int = 20) -> List[str]:
        """
        Legacy segmentation - code cũ
        Returns normalized dictionary forms suitable for JMdict matching
        """
        if not self.tokenizer_obj:
            if self.debug_mode:
                print("⚠️ SudachiPy not available, falling back to simple segmentation")
            return self._fallback_segmentation(text, max_segments)
        
        try:
            # Clean input text
            cleaned_text = self._clean_input_text(text)
            if not cleaned_text.strip():
                return []
            
            # Tokenize with different modes and combine results
            segments = set()
            
            # Mode A: Short unit segmentation (most granular)
            mode_a_segments = self._tokenize_with_mode(cleaned_text, tokenizer.Tokenizer.SplitMode.A)
            segments.update(mode_a_segments)
            
            # Mode B: Middle unit segmentation (balanced)
            mode_b_segments = self._tokenize_with_mode(cleaned_text, tokenizer.Tokenizer.SplitMode.B)
            segments.update(mode_b_segments)
            
            # Mode C: Long unit segmentation (compound-aware)
            mode_c_segments = self._tokenize_with_mode(cleaned_text, tokenizer.Tokenizer.SplitMode.C)
            segments.update(mode_c_segments)
            
            # Convert to list and sort by relevance
            final_segments = list(segments)
            final_segments = self._rank_segments_by_relevance(final_segments)
            
            if self.debug_mode:
                print(f"🔍 Legacy segments found: {final_segments[:max_segments]}")
            
            return final_segments[:max_segments]
            
        except Exception as e:
            if self.debug_mode:
                print(f"❌ Legacy segmentation failed: {e}")
            return self._fallback_segmentation(text, max_segments)
    
    def _tokenize_with_mode(self, text: str, mode: tokenizer.Tokenizer.SplitMode) -> List[str]:
        """Tokenize text with specific SudachiPy mode"""
        segments = []
        
        try:
            tokens = self.tokenizer_obj.tokenize(text, mode)
            
            for token in tokens:
                # Get normalized form (dictionary form)
                normalized_form = token.normalized_form()
                surface_form = token.surface()
                
                # Get part-of-speech info
                pos = token.part_of_speech()[0] if token.part_of_speech() else ""
                
                # Filter based on POS and usefulness
                if self._is_useful_token(normalized_form, surface_form, pos):
                    # Prefer normalized form for dictionary lookup
                    if normalized_form and len(normalized_form.strip()) > 0:
                        segments.append(normalized_form.strip())
                    elif surface_form and len(surface_form.strip()) > 0:
                        segments.append(surface_form.strip())
                
                if self.debug_mode:
                    print(f"   Token: {surface_form} -> {normalized_form} [{pos}]")
        
        except Exception as e:
            if self.debug_mode:
                print(f"⚠️ Tokenization failed for mode {mode}: {e}")
        
        return segments
    
    def _is_useful_token(self, normalized_form: str, surface_form: str, pos: str) -> bool:
        """Check if token is useful for dictionary lookup"""
        # Filter out empty or very short tokens
        form_to_check = normalized_form or surface_form
        if not form_to_check or len(form_to_check.strip()) < 1:
            return False
        
        # Filter out pure hiragana particles and short words
        if len(form_to_check) == 1 and self._is_hiragana(form_to_check):
            return False
        
        # Filter based on POS tags
        if any(filter_pos in pos for filter_pos in self.filter_pos_patterns):
            # Exception: Keep some longer particles that might be in dictionary
            if len(form_to_check) < 2:
                return False
        
        # Prefer useful POS types
        if any(useful_pos in pos for useful_pos in self.useful_pos_patterns):
            return True
        
        # Keep anything else that's not explicitly filtered and long enough
        return len(form_to_check) >= 2
    
    def _is_hiragana(self, text: str) -> bool:
        """Check if text is pure hiragana"""
        return all('\u3041' <= char <= '\u3096' for char in text)
    
    def _clean_input_text(self, text: str) -> str:
        """Clean input text for better segmentation"""
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', text.strip())
        
        # Remove certain punctuation that might interfere
        cleaned = re.sub(r'[「」『』【】〈〉《》（）()]', ' ', cleaned)
        
        return cleaned.strip()
    
    def _preserve_compound_interjections(self, text: str, segments: List[str]) -> List[str]:
        """Preserve compound interjections like おいおい that get split"""
        
        # Common compound interjections that should be kept whole
        compound_interjections = [
            'おいおい',   # hey hey
            'はいはい',   # yes yes (sarcastic)
            'まあまあ',   # well well
            'そうそう',   # right right
            'いやいや',   # no no
        ]
        
        # Check if original text contains compound interjections
        for compound in compound_interjections:
            if compound in text:
                # If the compound got split, add it back as whole
                if compound not in segments:
                    # Check if parts exist in segments
                    half = compound[:len(compound)//2]
                    if half in segments:
                        segments = [s for s in segments if s != half]  # Remove parts
                        segments.insert(0, compound)  # Add whole compound
        
        return segments
    
    def _rank_segments_by_relevance(self, segments: List[str]) -> List[str]:
        """Rank segments by relevance for dictionary lookup"""
        def segment_score(segment: str) -> Tuple[int, int, int]:
            # Score based on:
            # 1. Length (longer words are often more meaningful)
            # 2. Character type mix (kanji + hiragana is often good)
            # 3. Frequency heuristics
            
            length_score = len(segment)
            
            has_kanji = any('\u4e00' <= char <= '\u9faf' for char in segment)
            has_hiragana = any('\u3041' <= char <= '\u3096' for char in segment)
            has_katakana = any('\u30a1' <= char <= '\u30f6' for char in segment)
            
            type_score = 0
            if has_kanji:
                type_score += 3
            if has_hiragana:
                type_score += 1
            if has_katakana:
                type_score += 2
            
            # Prefer certain patterns
            pattern_score = 0
            if has_kanji and has_hiragana:  # Mixed kanji-hiragana (common words)
                pattern_score += 2
            if len(segment) >= 3:  # Longer segments are often content words
                pattern_score += 1
            
            return (type_score, length_score, pattern_score)
        
        # Sort by score (descending) then remove duplicates while preserving order
        scored_segments = [(segment, segment_score(segment)) for segment in segments]
        scored_segments.sort(key=lambda x: x[1], reverse=True)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_segments = []
        for segment, _ in scored_segments:
            if segment not in seen:
                seen.add(segment)
                unique_segments.append(segment)
        
        return unique_segments
    
    def _is_useful_token_for_pure_segmentation(self, surface_form: str, pos: str) -> bool:
        """Filter chỉ dựa trên surface form, không care normalized form"""
        # Filter empty
        if not surface_form or len(surface_form.strip()) < 1:
            return False
        
        # Filter very short hiragana particles
        if len(surface_form) == 1 and self._is_hiragana(surface_form):
            return False
        
        # Filter based on POS (giống cũ)
        if any(filter_pos in pos for filter_pos in self.filter_pos_patterns):
            if len(surface_form) < 2:
                return False
        
        return True  # Giữ tất cả surface forms khác
    
    def _rank_surface_forms(self, segments: List[str]) -> List[str]:
        """Rank surface forms by learning relevance"""
        def surface_score(segment: str) -> Tuple[int, int, int]:
            length_score = len(segment)
            
            has_kanji = any('\u4e00' <= char <= '\u9faf' for char in segment)
            has_hiragana = any('\u3041' <= char <= '\u3096' for char in segment)
            has_katakana = any('\u30a1' <= char <= '\u30f6' for char in segment)
            
            type_score = 0
            if has_kanji:
                type_score += 3
            if has_hiragana:
                type_score += 2  # Higher priority for hiragana in pure mode
            if has_katakana:
                type_score += 2
            
            # Prefer mixed forms and longer segments
            pattern_score = 0
            if has_kanji and has_hiragana:
                pattern_score += 2
            if len(segment) >= 2:  # Meaningful segments
                pattern_score += 1
            
            return (type_score, length_score, pattern_score)
        
        # Sort by score then remove duplicates
        scored_segments = [(segment, surface_score(segment)) for segment in segments]
        scored_segments.sort(key=lambda x: x[1], reverse=True)
        
        seen = set()
        unique_segments = []
        for segment, _ in scored_segments:
            if segment not in seen:
                seen.add(segment)
                unique_segments.append(segment)
        
        return unique_segments
    
    def _make_normalization_decision(self, surface_form: str, normalized_form: str, pos_list: List[str]) -> str:
        """Final decision with multiple factors"""
        
        # Factor 1: POS-based clear inflection
        if self._is_clear_inflection(surface_form, normalized_form, pos_list):
            return normalized_form
        
        # Factor 2: Morphological analysis
        change_type = self._analyze_morphological_change(surface_form, normalized_form)
        if self._should_normalize_based_on_change_type(change_type):
            return normalized_form
        
        # Factor 3: Ambiguity preservation for learning
        if self._is_learning_valuable_ambiguity(surface_form, normalized_form):
            return surface_form  # Keep かんじ for multiple kanji learning
        
        # Default: preserve surface form when uncertain
        return surface_form
    
    def _is_clear_inflection(self, surface_form: str, normalized_form: str, pos_list: List[str]) -> bool:
        """Detect clear inflected forms"""
        
        if not pos_list or len(pos_list) < 2:
            return False
        
        pos_major = pos_list[0]      # 動詞, 形容詞, etc.
        conjugation_form = pos_list[5] if len(pos_list) > 5 else ""  # 連用形, 過去形, etc.
        
        # Case 1: Verb inflections (CHẮC CHẮN là chia thể)
        if '動詞' in pos_major:
            # Check conjugation form indicates clear inflection
            clear_inflections = [
                '連用形',    # te-form: 食べて
                '過去形',    # past: 食べた
                '進行形',    # progressive: 食べている  
                '仮定形',    # conditional: 食べれば
                '命令形'     # imperative: 食べろ
            ]
            
            if any(infl in conjugation_form for infl in clear_inflections):
                return True
                
            # Also check surface patterns for compound forms
            progressive_patterns = ['ている', 'てる', 'とる']
            if any(surface_form.endswith(pattern) for pattern in progressive_patterns):
                return True
        
        # Case 2: i-Adjective inflections
        if '形容詞' in pos_major and len(pos_list) > 1 and 'い' in pos_list[1]:
            inflected_endings = ['かった', 'くて', 'ければ', 'かろう']
            if any(surface_form.endswith(ending) for ending in inflected_endings):
                return True
        
        # Case 3: Particle attachment detection
        if surface_form != normalized_form:
            # If surface is longer, might have particle attached
            if len(surface_form) > len(normalized_form):
                common_particles = ['は', 'が', 'を', 'に', 'で', 'と', 'も', 'から', 'まで']
                for particle in common_particles:
                    if surface_form.endswith(particle) and surface_form[:-len(particle)] == normalized_form:
                        return True
        
        return False  # Default: không chắc chắn → giữ surface form
    
    def _analyze_morphological_change(self, surface_form: str, normalized_form: str) -> str:
        """Analyze what type of change occurred"""
        
        if surface_form == normalized_form:
            return "no_change"
        
        # Detect suffix addition (particles, inflections)
        if normalized_form in surface_form:
            if surface_form.startswith(normalized_form):
                suffix = surface_form[len(normalized_form):]
                if len(suffix) <= 3:  # Short suffix likely particle/inflection
                    return "suffix_addition"
        
        # Detect sound changes (kana to kanji conversion)
        if self._is_pure_kana(surface_form) and self._has_kanji(normalized_form):
            return "kana_to_kanji"
        
        # Detect stem changes (irregular verbs)
        if self._similar_pronunciation(surface_form, normalized_form):
            return "stem_change"
        
        return "unknown_change"
    
    def _should_normalize_based_on_change_type(self, change_type: str) -> bool:
        """Decide normalization based on change analysis"""
        
        normalize_cases = [
            "suffix_addition",  # 食べている → 食べる (clear inflection)
            "stem_change"       # 行った → 行く (irregular but clear)
        ]
        
        preserve_cases = [
            "kana_to_kanji",    # かんじ → 漢字 (ambiguous conversion)
            "unknown_change"    # Uncertain cases
        ]
        
        return change_type in normalize_cases
    
    def _is_learning_valuable_ambiguity(self, surface_form: str, normalized_form: str) -> bool:
        """Check if preserving ambiguity has learning value"""
        
        # Pure kana that could map to multiple kanji
        if self._is_pure_kana(surface_form) and self._has_kanji(normalized_form):
            # Common ambiguous readings that should be preserved
            ambiguous_readings = [
                'かんじ',    # 感じ, 漢字, 監事
                'こうえん',  # 公園, 講演, 後援
                'きかい',    # 機会, 機械, 危害
                'しょうかい', # 紹介, 商会, 照会
                'おいおい'   # Hey vs 追々
            ]
            
            if surface_form in ambiguous_readings:
                return True
        
        return False
    
    def _is_pure_kana(self, text: str) -> bool:
        """Check if text is pure hiragana or katakana"""
        return all(('\u3041' <= char <= '\u3096') or ('\u30a1' <= char <= '\u30f6') for char in text)
    
    def _has_kanji(self, text: str) -> bool:
        """Check if text contains kanji"""
        return any('\u4e00' <= char <= '\u9faf' for char in text)
    
    def _similar_pronunciation(self, text1: str, text2: str) -> bool:
        """Check if two texts have similar pronunciation (simple heuristic)"""
        # Simple check for now - could be enhanced with phonetic analysis
        return len(text1) == len(text2) and abs(len(text1) - len(text2)) <= 1
    
    def _fallback_segmentation(self, text: str, max_segments: int) -> List[str]:
        """Fallback to simple regex segmentation if SudachiPy fails"""
        if self.debug_mode:
            print("🔄 Using fallback regex segmentation")
        
        # Clean text - remove punctuation but keep Japanese characters
        cleaned = re.sub(r'[（）()「」【】\s]+', ' ', text)
        
        # Split by spaces and common delimiters
        parts = re.split(r'[\s\(\)（）]+', cleaned)
        parts = [p.strip() for p in parts if p.strip()]
        
        segments = []
        
        for part in parts:
            if len(part) <= 3:
                segments.append(part)
            else:
                # Try to break long parts into meaningful segments
                segments.append(part)
                for i in range(2, min(len(part), 6)):
                    segments.append(part[:i])
                    if i < len(part):
                        segments.append(part[-i:])
                
        # Remove duplicates and sort by length (longer first)
        segments = list(set(segments))
        segments.sort(key=len, reverse=True)
        
        return segments[:max_segments]

# Global instance for easy access
_sudachi_segmenter = None

def get_sudachi_segmenter(debug_mode=False):
    """Get global SudachiSegmenter instance"""
    global _sudachi_segmenter
    if _sudachi_segmenter is None:
        _sudachi_segmenter = SudachiSegmenter(debug_mode=debug_mode)
    return _sudachi_segmenter