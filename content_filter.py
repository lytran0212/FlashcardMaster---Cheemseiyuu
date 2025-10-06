#!/usr/bin/env python3
"""
Content Filter Module
Sàng lọc cuối cùng để hiển thị clean text trước khi ra app
"""

import re
import json
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict

class ContentFilter:
    """Filter để làm sạch content trước khi hiển thị cho user"""
    
    def __init__(self, debug_mode=False):
        self.debug_mode = debug_mode
        
        # Raw structure patterns cần detect
        self.raw_structure_patterns = {
            'dict_literal': r"\{'content':\s*'([^']+)',\s*'tag':\s*'[^']+'\}",
            'dict_literal_double': r'\{"content":\s*"([^"]+)",\s*"tag":\s*"[^"]+"\}',
            'json_structure': r'"content":\s*"([^"]+)",\s*"tag":\s*"[^"]+"',
            'mixed_dict': r"\{'content':\s*'([^']+)'[^}]*\}",
            'content_tag_pair': r"'content':\s*'([^']+)'",
        }
        
        # Metadata terms cần loại bỏ
        self.metadata_terms = {
            'html_tags': {'ul', 'li', 'div', 'span', 'table', 'tr', 'td', 'p', 'br'},
            'language_codes': {'en', 'jp', 'ja', 'english', 'japanese', 'lang'},
            'styling': {'circle', 'disc', 'square', 'listStyleType', 'style'},
            'content_types': {'structured-content', 'glossary', 'examples', 'references', 'forms'},
            'technical': {'tag', 'content', 'data', 'type', 'class', 'id'}
        }
        
        # Flatten metadata terms for easier checking
        self.all_metadata_terms = set()
        for category, terms in self.metadata_terms.items():
            self.all_metadata_terms.update(terms)
        
        # Quality validation settings
        self.quality_config = {
            'min_length': 2,
            'min_meaningful_ratio': 0.6,
            'max_metadata_ratio': 0.3,
            'forbidden_starts': ['[', '{', '"content":', "'content':", 'tag:', 'data:', 'style:'],
            'forbidden_patterns': [r'^\s*\{.*\}\s*$', r'^\s*\[.*\]\s*$']
        }
        
        # Statistics tracking
        self.filter_stats = {
            'total_processed': 0,
            'raw_structures_detected': 0,
            'metadata_removed': 0,
            'quality_filtered': 0,
            'final_results': 0
        }
    
    def filter_for_display(self, results: List[str]) -> List[str]:
        """Main entry point for filtering results before display"""
        if not results:
            if self.debug_mode:
                print("🔍 ContentFilter: Empty input results")
            return results
        
        self.filter_stats['total_processed'] += len(results)
        
        if self.debug_mode:
            print(f"\n🧹 ContentFilter: Processing {len(results)} results")
            print("=" * 50)
        
        filtered_results = []
        
        for i, result in enumerate(results):
            if self.debug_mode:
                print(f"\n📋 Input {i+1}: {result[:100]}{'...' if len(result) > 100 else ''}")
            
            # Step 1: Extract clean text from raw structures
            extracted_text = self._extract_clean_text(result)
            if self.debug_mode:
                print(f"   🔧 After extraction: {extracted_text[:80]}{'...' if len(extracted_text) > 80 else ''}")
            
            # Step 2: Remove metadata
            cleaned_text = self._remove_metadata(extracted_text)
            if self.debug_mode:
                print(f"   🧽 After metadata removal: {cleaned_text[:80]}{'...' if len(cleaned_text) > 80 else ''}")
            
            # Step 3: Quality validation
            if self._validate_content_quality(cleaned_text):
                # Step 4: Final formatting
                formatted_text = self._apply_final_formatting(cleaned_text)
                filtered_results.append(formatted_text)
                if self.debug_mode:
                    print(f"   ✅ Final result: {formatted_text}")
            else:
                if self.debug_mode:
                    print(f"   ❌ Filtered out due to quality check")
                self.filter_stats['quality_filtered'] += 1
        
        self.filter_stats['final_results'] += len(filtered_results)
        
        if self.debug_mode:
            print(f"\n📊 Filter Results: {len(results)} → {len(filtered_results)}")
            self._print_filter_stats()
        
        # Fallback: if nothing survived filtering, return basic cleanup of original
        if not filtered_results and results:
            if self.debug_mode:
                print("🆘 No results survived filtering, applying basic cleanup")
            fallback_results = [self._basic_cleanup(result) for result in results[:3]]  # Max 3 fallback
            return [r for r in fallback_results if r and len(r.strip()) > 0]
        
        return filtered_results
    
    def _extract_clean_text(self, raw_content: str) -> str:
        """Extract clean text from raw structures like {'content': 'text', 'tag': 'li'}"""
        if not isinstance(raw_content, str):
            return str(raw_content)
        
        content = raw_content.strip()
        
        # Check for raw dictionary/JSON structures
        for pattern_name, pattern in self.raw_structure_patterns.items():
            matches = re.findall(pattern, content)
            if matches:
                if self.debug_mode:
                    print(f"     🎯 Detected {pattern_name}: {len(matches)} matches")
                self.filter_stats['raw_structures_detected'] += 1
                
                # Extract content from matches
                extracted_content = ', '.join(matches)
                return extracted_content
        
        # Try to extract content from JSON-like strings
        if (content.startswith('{') and content.endswith('}')) or \
           (content.startswith('[') and content.endswith(']')):
            try:
                # Try to parse as JSON
                parsed = json.loads(content)
                if isinstance(parsed, dict) and 'content' in parsed:
                    return str(parsed['content'])
                elif isinstance(parsed, list):
                    contents = []
                    for item in parsed:
                        if isinstance(item, dict) and 'content' in item:
                            contents.append(str(item['content']))
                    if contents:
                        return ', '.join(contents)
            except json.JSONDecodeError:
                pass
        
        return content
    
    def _remove_metadata(self, text: str) -> str:
        """Remove metadata terms and technical artifacts"""
        if not text:
            return text
        
        original_text = text
        
        # Split by commas to handle comma-separated values
        parts = [part.strip() for part in text.split(',')]
        cleaned_parts = []
        
        for part in parts:
            # Skip empty parts
            if not part:
                continue
            
            # Remove emoji prefixes for processing
            part_content = part
            emoji_prefix = ""
            if part.startswith(('💡', '📝', '🔍', '📖')):
                emoji_prefix = part[:2]
                part_content = part[2:].strip()
            
            # Check if this part is metadata
            if self._is_metadata_term(part_content):
                if self.debug_mode:
                    print(f"     🗑️  Removing metadata: '{part_content}'")
                self.filter_stats['metadata_removed'] += 1
                continue
            
            # Keep meaningful content
            if len(part_content) > 1:  # Avoid single chars unless meaningful
                if emoji_prefix:
                    cleaned_parts.append(emoji_prefix + " " + part_content)
                else:
                    cleaned_parts.append(part_content)
        
        cleaned_text = ', '.join(cleaned_parts)
        
        # Additional cleanup patterns
        cleanup_patterns = [
            (r'\s*,\s*,\s*', ', '),  # Multiple commas
            (r'^,\s*', ''),           # Leading comma
            (r'\s*,$', ''),           # Trailing comma
            (r'\s+', ' '),            # Multiple spaces
        ]
        
        for pattern, replacement in cleanup_patterns:
            cleaned_text = re.sub(pattern, replacement, cleaned_text)
        
        return cleaned_text.strip()
    
    def _is_metadata_term(self, term: str) -> bool:
        """Check if a term is metadata that should be removed"""
        term_lower = term.lower().strip()
        
        # Direct metadata term check
        if term_lower in self.all_metadata_terms:
            return True
        
        # Pattern-based metadata detection
        metadata_patterns = [
            r'^(list|ul|li|div|span)$',
            r'^(en|jp|ja|english|japanese)$',
            r'^(circle|disc|square)$',
            r'^structured-content$',
            r'^tag$',
            r'^content$',
            r'^data$',
            r'^style$',
        ]
        
        for pattern in metadata_patterns:
            if re.match(pattern, term_lower):
                return True
        
        return False
    
    def _validate_content_quality(self, text: str) -> bool:
        """Validate if content meets quality standards"""
        if not text or not text.strip():
            return False
        
        text = text.strip()
        
        # Check minimum length
        if len(text) < self.quality_config['min_length']:
            return False
        
        # Check forbidden starts
        for forbidden in self.quality_config['forbidden_starts']:
            if text.startswith(forbidden):
                return False
        
        # Check forbidden patterns
        for pattern in self.quality_config['forbidden_patterns']:
            if re.match(pattern, text):
                return False
        
        # Check meaningful content ratio
        meaningful_chars = len(re.findall(r'[a-zA-Z\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF0-9]', text))
        total_chars = len(text)
        
        if total_chars > 0:
            meaningful_ratio = meaningful_chars / total_chars
            if meaningful_ratio < self.quality_config['min_meaningful_ratio']:
                return False
        
        # Check if mostly metadata
        words = text.lower().split()
        metadata_words = sum(1 for word in words if word.strip('.,!?') in self.all_metadata_terms)
        
        if len(words) > 0:
            metadata_ratio = metadata_words / len(words)
            if metadata_ratio > self.quality_config['max_metadata_ratio']:
                return False
        
        return True
    
    def _apply_final_formatting(self, text: str) -> str:
        """Apply consistent formatting for display"""
        if not text:
            return text
        
        text = text.strip()
        
        # Add emoji prefix if not present
        if not text.startswith(('💡', '📝', '🔍', '📖')):
            text = f"💡 {text}"
        
        # Ensure proper capitalization for first word after emoji
        if len(text) > 3:
            first_char_idx = 3 if text.startswith(('💡 ', '📝 ')) else 0
            if first_char_idx < len(text) and text[first_char_idx].isalpha():
                text = text[:first_char_idx] + text[first_char_idx].upper() + text[first_char_idx + 1:]
        
        return text
    
    def _basic_cleanup(self, text: str) -> str:
        """Basic cleanup as fallback when main filtering fails"""
        if not text:
            return text
        
        # Remove obvious technical artifacts
        text = re.sub(r'\{[^}]*\}', '', text)  # Remove {...}
        text = re.sub(r'\[[^\]]*\]', '', text)  # Remove [...]
        text = re.sub(r'["\']content["\']:\s*["\']([^"\']+)["\']', r'\1', text)  # Extract from "content": "..."
        
        # Clean up spacing
        text = re.sub(r'\s+', ' ', text)
        text = text.strip(' ,')
        
        if text and not text.startswith(('💡', '📝')):
            text = f"💡 {text}"
        
        return text
    
    def _print_filter_stats(self):
        """Print filtering statistics for debugging"""
        print("\n📈 CONTENT FILTER STATISTICS:")
        print("-" * 30)
        for key, value in self.filter_stats.items():
            print(f"  {key}: {value}")
        
        if self.filter_stats['total_processed'] > 0:
            success_rate = (self.filter_stats['final_results'] / self.filter_stats['total_processed']) * 100
            print(f"  Success rate: {success_rate:.1f}%")
    
    def get_filter_stats(self) -> Dict[str, int]:
        """Get current filter statistics"""
        return self.filter_stats.copy()
    
    def reset_stats(self):
        """Reset filter statistics"""
        for key in self.filter_stats:
            self.filter_stats[key] = 0

# Convenience functions for easy integration
def filter_content_for_display(results: List[str], debug_mode: bool = False) -> List[str]:
    """Convenience function for filtering content"""
    filter_instance = ContentFilter(debug_mode=debug_mode)
    return filter_instance.filter_for_display(results)

def extract_clean_text(raw_content: str, debug_mode: bool = False) -> str:
    """Convenience function for extracting clean text from raw structures"""
    filter_instance = ContentFilter(debug_mode=debug_mode)
    return filter_instance._extract_clean_text(raw_content)

# Test function
def test_content_filter():
    """Test the content filter with sample data"""
    print("🧪 Testing Content Filter")
    print("=" * 40)
    
    test_cases = [
        "💡 safe, secure, en, ul, circle, structured-content",
        "{'content': 'bumpkin', 'tag': 'li'}",
        "💡 repetition mark in katakana, katakana, en, circle, ul, structured-content",
        "{'content': 'unrefined person recently arrived from the countryside', 'tag': 'li'}",
        "[{'content': 'safe', 'tag': 'li'}, {'content': 'secure', 'tag': 'li'}]"
    ]
    
    filter_instance = ContentFilter(debug_mode=True)
    
    for i, test_case in enumerate(test_cases):
        print(f"\n🧪 Test Case {i+1}:")
        print(f"Input: {test_case}")
        result = filter_instance.filter_for_display([test_case])
        print(f"Output: {result}")
    
    print("\n" + "=" * 40)
    filter_instance._print_filter_stats()

if __name__ == "__main__":
    test_content_filter()