#!/usr/bin/env python3
"""
Enhanced JMdict Parser System
Phase 2-3: Comprehensive recursive parser with pattern-specific handlers
"""

import json
from typing import List, Dict, Any, Tuple, Set
from collections import defaultdict

class EnhancedJMdictParser:
    """Advanced recursive parser supporting all detected patterns"""
    
    def __init__(self, debug_mode=False):
        self.debug_mode = debug_mode
        self.pattern_handlers = {
            'dict->dict->dict->primitive': self._handle_triple_dict,
            'dict->dict->list->dict->primitive': self._handle_dict_dict_list_dict,
            'dict->list->dict->list->dict->primitive': self._handle_dict_list_dict_list_dict,
            'dict->list->dict->dict->primitive': self._handle_dict_list_dict_dict,
            'dict->dict->list->dict->list->dict->primitive': self._handle_complex_nested,
            'dict->dict->list->primitive_str': self._handle_dict_dict_list_str,
            'dict->list->dict->primitive_str': self._handle_dict_list_dict_str,
            'dict->dict->dict->list->dict->primitive': self._handle_deepest_nested
        }
        
        # Content type extractors
        self.content_extractors = {
            'glossary': self._extract_glossary_content,
            'examples': self._extract_example_content,
            'references': self._extract_reference_content,
            'formsTable': self._extract_forms_content,
            'notes': self._extract_notes_content,
            'refGlosses': self._extract_ref_glosses_content,
            'sourceLanguages': self._extract_source_languages,
            'infoGlossary': self._extract_info_glossary,
            'antonyms': self._extract_antonyms_content
        }
        
        self.parsing_stats = defaultdict(int)
    
    def parse_definition(self, definition):
        """Main entry point for parsing any definition structure"""
        if not isinstance(definition, dict):
            return [str(definition)]
        
        # Detect pattern
        pattern = self._detect_pattern(definition)
        self.parsing_stats[pattern] += 1
        
        if self.debug_mode:
            print(f"🔍 Detected pattern: {pattern}")
        
        # Use pattern-specific handler
        if pattern in self.pattern_handlers:
            result = self.pattern_handlers[pattern](definition)
        else:
            # Fallback to recursive extraction
            result = self._recursive_extract_all_content(definition)
        
        # Clean and format results
        return self._clean_results(result)
    
    def _detect_pattern(self, data, path="dict->"):
        """Detect pattern signature for data structure"""
        if isinstance(data, dict):
            if 'content' in data:
                content = data['content']
                if isinstance(content, dict):
                    return self._detect_pattern(content, path + "dict->")
                elif isinstance(content, list):
                    if len(content) > 0:
                        return self._detect_pattern(content[0], path + "list->")
                    else:
                        return path + "list_empty"
                else:
                    return path + f"primitive_{type(content).__name__}"
            else:
                return path + "dict_terminal"
        elif isinstance(data, list):
            if len(data) > 0:
                return self._detect_pattern(data[0], path + "list->")
            else:
                return path + "list_empty"
        else:
            return path + f"primitive_{type(data).__name__}"
    
    # Pattern-specific handlers
    
    def _handle_triple_dict(self, definition):
        """Handle dict->dict->dict->primitive pattern"""
        results = []
        content = definition.get('content', {})
        
        if isinstance(content, dict):
            inner_content = content.get('content', {})
            if isinstance(inner_content, dict):
                # Extract content from the innermost dict
                final_content = inner_content.get('content', '')
                if final_content:
                    content_type = self._get_content_type(definition)
                    results.append(self._format_content(final_content, content_type))
        
        return results
    
    def _handle_dict_dict_list_dict(self, definition):
        """Handle dict->dict->list->dict->primitive pattern"""
        results = []
        content = definition.get('content', {})
        
        if isinstance(content, dict):
            inner_content = content.get('content', [])
            if isinstance(inner_content, list):
                for item in inner_content:
                    if isinstance(item, dict):
                        item_content = item.get('content', '')
                        if item_content:
                            content_type = self._get_content_type(definition)
                            results.append(self._format_content(item_content, content_type))
        
        return results
    
    def _handle_dict_list_dict_list_dict(self, definition):
        """Handle dict->list->dict->list->dict->primitive pattern"""
        results = []
        content = definition.get('content', [])
        
        if isinstance(content, list):
            for outer_item in content:
                if isinstance(outer_item, dict):
                    outer_content = outer_item.get('content', [])
                    if isinstance(outer_content, list):
                        for inner_item in outer_content:
                            if isinstance(inner_item, dict):
                                inner_content = inner_item.get('content', '')
                                if inner_content:
                                    content_type = self._get_content_type(outer_item)
                                    results.append(self._format_content(inner_content, content_type))
        
        return results
    
    def _handle_dict_list_dict_dict(self, definition):
        """Handle dict->list->dict->dict->primitive pattern"""
        results = []
        content = definition.get('content', [])
        
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    item_content = item.get('content', {})
                    if isinstance(item_content, dict):
                        final_content = item_content.get('content', '')
                        if final_content:
                            content_type = self._get_content_type(item)
                            results.append(self._format_content(final_content, content_type))
        
        return results
    
    def _handle_complex_nested(self, definition):
        """Handle dict->dict->list->dict->list->dict->primitive pattern"""
        results = []
        content = definition.get('content', {})
        
        if isinstance(content, dict):
            level2 = content.get('content', [])
            if isinstance(level2, list):
                for item in level2:
                    if isinstance(item, dict):
                        level3 = item.get('content', [])
                        if isinstance(level3, list):
                            for subitem in level3:
                                if isinstance(subitem, dict):
                                    final_content = subitem.get('content', '')
                                    if final_content:
                                        content_type = self._get_content_type(item)
                                        results.append(self._format_content(final_content, content_type))
        
        return results
    
    def _handle_dict_dict_list_str(self, definition):
        """Handle dict->dict->list->primitive_str pattern (for 師匠 Entry 1)"""
        results = []
        content = definition.get('content', {})
        
        if isinstance(content, dict):
            inner_content = content.get('content', [])
            if isinstance(inner_content, list):
                # Extract meanings from list items
                meanings = []
                for item in inner_content:
                    if isinstance(item, dict):
                        # Handle dict items with 'content' field
                        item_content = item.get('content', '')
                        if item_content:
                            meanings.append(str(item_content))
                    elif isinstance(item, str):
                        # Handle direct string items
                        meanings.append(item)
                
                if meanings:
                    content_type = self._get_content_type(content)
                    if content_type == 'glossary':
                        results.append(f"💡 {', '.join(meanings)}")
                    else:
                        results.extend(meanings)
        
        return results
    
    def _handle_dict_list_dict_str(self, definition):
        """Handle dict->list->dict->primitive_str pattern (for 師匠 Entry 2)"""
        results = []
        content = definition.get('content', [])
        
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    # Check if this is glossary content
                    content_type = self._get_content_type(item)
                    item_content = item.get('content', {})
                    
                    if isinstance(item_content, dict):
                        final_content = item_content.get('content', '')
                        if final_content:
                            if content_type == 'glossary':
                                results.append(f"💡 {final_content}")
                            else:
                                results.append(str(final_content))
                    elif isinstance(item_content, str):
                        if content_type == 'glossary':
                            results.append(f"💡 {item_content}")
                        else:
                            results.append(item_content)
        
        return results
    
    def _handle_deepest_nested(self, definition):
        """Handle dict->dict->dict->list->dict->primitive pattern"""
        results = []
        content = definition.get('content', {})
        
        if isinstance(content, dict):
            level2 = content.get('content', {})
            if isinstance(level2, dict):
                level3 = level2.get('content', [])
                if isinstance(level3, list):
                    for item in level3:
                        if isinstance(item, dict):
                            final_content = item.get('content', '')
                            if final_content:
                                content_type = self._get_content_type(definition)
                                results.append(self._format_content(final_content, content_type))
        
        return results
    
    # Content type-specific extractors
    
    def _extract_glossary_content(self, content, metadata=None):
        """Extract glossary/meaning content"""
        if isinstance(content, str):
            return f"💡 {content}"
        elif isinstance(content, list):
            meanings = [str(item) for item in content if item]
            return f"💡 {', '.join(meanings)}" if meanings else None
        return None
    
    def _extract_example_content(self, content, metadata=None):
        """Extract example sentences with improved detection logic"""
        jp_example = None
        en_example = None
        
        if isinstance(content, list):
            # Check container style first
            container_has_jp_marker = any(
                item.get('style', {}).get('listStyleType') == "'🇯🇵 '"
                for item in content if isinstance(item, dict)
            )
            
            for item in content:
                if isinstance(item, dict):
                    text_content = item.get('content', '')
                    if not text_content:
                        continue
                        
                    style = item.get('style', {})
                    list_style = style.get('listStyleType', '')
                    lang = item.get('lang', '')
                    
                    # English detection (has explicit marker)
                    if "'🇬🇧 '" in list_style or lang == 'en':
                        en_example = text_content
                    # Japanese detection (explicit marker)
                    elif "'🇯🇵 '" in list_style:
                        jp_example = text_content
                    # Fallback for items without explicit marker
                    elif not jp_example and lang != 'en':
                        # If no JP example yet and this isn't explicitly English, assume Japanese
                        jp_example = text_content
        
        if jp_example or en_example:
            example_text = "📝 "
            if jp_example:
                example_text += f"🇯🇵 {jp_example}"
            if en_example:
                if jp_example:
                    example_text += f"\n     🇬🇧 {en_example}"
                else:
                    example_text += f"🇬🇧 {en_example}"
            return example_text
        
        return None
    
    def _extract_reference_content(self, content, metadata=None):
        """Extract cross-references"""
        if isinstance(content, list):
            refs = []
            for item in content:
                if isinstance(item, dict):
                    ref_content = item.get('content', '')
                    if ref_content and isinstance(ref_content, str):
                        refs.append(ref_content)
            if refs:
                return f"➡️ See: {', '.join(refs)}"
        return None
    
    def _extract_forms_content(self, content, metadata=None):
        """Extract alternative forms/readings"""
        if isinstance(content, list):
            forms = []
            for item in content:
                if isinstance(item, str):
                    forms.append(item)
            if forms:
                return f"📝 Forms: {', '.join(forms)}"
        return None
    
    def _extract_notes_content(self, content, metadata=None):
        """Extract notes and additional information"""
        if isinstance(content, str):
            return f"📋 Note: {content}"
        return None
    
    def _extract_ref_glosses_content(self, content, metadata=None):
        """Extract reference glosses"""
        if isinstance(content, str):
            return f"🔗 {content}"
        return None
    
    def _extract_source_languages(self, content, metadata=None):
        """Extract source language information"""
        if isinstance(content, str):
            return f"🌐 From: {content}"
        return None
    
    def _extract_info_glossary(self, content, metadata=None):
        """Extract info glossary content"""
        if isinstance(content, str):
            return f"ℹ️ {content}"
        return None
    
    def _extract_antonyms_content(self, content, metadata=None):
        """Extract antonym information"""
        if isinstance(content, str):
            return f"🔄 Antonym: {content}"
        return None
    
    # Helper methods
    
    def _get_content_type(self, definition_part):
        """Extract content type from definition structure"""
        if isinstance(definition_part, dict):
            data = definition_part.get('data', {})
            if isinstance(data, dict):
                return data.get('content', 'unknown')
        return 'unknown'
    
    def _format_content(self, content, content_type):
        """Format content based on its type"""
        if content_type in self.content_extractors:
            formatted = self.content_extractors[content_type](content)
            if formatted:
                return formatted
        
        # Default formatting
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            return ', '.join(str(item) for item in content if item)
        else:
            return str(content)
    
    def _recursive_extract_all_content(self, data, target_types=None):
        """Fallback recursive content extraction"""
        if target_types is None:
            target_types = ['glossary', 'examples', 'references', 'forms']
        
        results = []
        
        def traverse(obj, depth=0):
            if depth > 15:  # Prevent infinite recursion
                return
                
            if isinstance(obj, dict):
                # Check if this is target content
                content_type = self._get_content_type(obj)
                if content_type in target_types:
                    content = obj.get('content', '')
                    if content:
                        formatted = self._format_content(content, content_type)
                        if formatted:
                            results.append(formatted)
                
                # Recurse into nested structures
                for key, value in obj.items():
                    if key == 'content':
                        traverse(value, depth + 1)
                        
            elif isinstance(obj, list):
                for item in obj:
                    traverse(item, depth + 1)
        
        traverse(data)
        return results
    
    def _clean_results(self, results):
        """Clean and deduplicate results"""
        if not results:
            return ["[No content found]"]
        
        # Remove duplicates while preserving order
        seen = set()
        cleaned = []
        for result in results:
            if result and result not in seen:
                cleaned.append(result)
                seen.add(result)
        
        return cleaned if cleaned else ["[No valid content]"]
    
    def get_parsing_stats(self):
        """Return parsing statistics"""
        return dict(self.parsing_stats)
    
    def reset_stats(self):
        """Reset parsing statistics"""
        self.parsing_stats.clear()

# Test the parser with the 師匠 case
def test_sishou_parsing():
    """Test parsing with the specific 師匠 entries"""
    parser = EnhancedJMdictParser(debug_mode=True)
    
    # 師匠 Entry 1: dict->dict->list pattern
    sishou_entry1 = {
        'content': {
            'content': [
                {'content': 'master', 'tag': 'li'}, 
                {'content': 'teacher', 'tag': 'li'}
            ], 
            'data': {'content': 'glossary'}, 
            'lang': 'en', 
            'style': {'listStyleType': 'circle'}, 
            'tag': 'ul'
        }, 
        'type': 'structured-content'
    }
    
    print("🧪 Testing 師匠 Entry 1:")
    result1 = parser.parse_definition(sishou_entry1)
    print(f"Result: {result1}")
    
    # 師匠 Entry 2: dict->list->dict->dict pattern  
    sishou_entry2 = {
        'content': [
            {
                'content': {'content': 'stable master', 'tag': 'li'}, 
                'data': {'content': 'glossary'}, 
                'lang': 'en', 
                'style': {'listStyleType': 'circle'}, 
                'tag': 'ul'
            }
        ], 
        'type': 'structured-content'
    }
    
    print("\n🧪 Testing 師匠 Entry 2:")
    result2 = parser.parse_definition(sishou_entry2)
    print(f"Result: {result2}")
    
    print(f"\n📊 Parsing stats: {parser.get_parsing_stats()}")
    
    return result1, result2

if __name__ == "__main__":
    # Run test
    test_sishou_parsing()