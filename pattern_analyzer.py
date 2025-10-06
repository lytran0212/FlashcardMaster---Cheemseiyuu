#!/usr/bin/env python3
"""
Pattern Analyzer for JMdict Data Structures
Phase 1: Comprehensive pattern analysis and classification
"""

import json
import os
from collections import defaultdict, Counter
from typing import Dict, List, Any, Tuple
import pickle

class JMdictPatternAnalyzer:
    def __init__(self):
        self.patterns = defaultdict(list)
        self.pattern_signatures = {}
        self.content_types = defaultdict(int)
        self.structure_depths = defaultdict(int)
        self.sample_data = {}
        
    def analyze_all_term_banks(self, folder_path="JMdict_english_with_examples"):
        """Analyze all available term bank files"""
        print("🔍 Starting comprehensive pattern analysis...")
        
        total_entries = 0
        processed_files = 0
        
        # Process all available term bank files
        for i in range(1, 53):
            filepath = os.path.join(folder_path, f"term_bank_{i}.json")
            if os.path.exists(filepath):
                print(f"📂 Processing {filepath}...")
                entries_count = self._analyze_single_file(filepath)
                total_entries += entries_count
                processed_files += 1
                print(f"   ✅ {entries_count} entries processed")
        
        print(f"\n📊 Analysis complete:")
        print(f"   Files processed: {processed_files}")
        print(f"   Total entries: {total_entries}")
        print(f"   Unique patterns found: {len(self.patterns)}")
        
        return self._generate_analysis_report()
    
    def _analyze_single_file(self, filepath):
        """Analyze patterns in a single term bank file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            for i, entry in enumerate(data):
                if len(entry) >= 6 and isinstance(entry[5], list):
                    for j, definition in enumerate(entry[5]):
                        if isinstance(definition, dict):
                            self._analyze_definition_structure(
                                definition, 
                                f"{os.path.basename(filepath)}:{i}:{j}",
                                entry[0]  # kanji
                            )
            
            return len(data)
            
        except Exception as e:
            print(f"❌ Error processing {filepath}: {e}")
            return 0
    
    def _analyze_definition_structure(self, definition, location, kanji):
        """Analyze the structure of a single definition"""
        pattern_signature = self._generate_pattern_signature(definition)
        depth = self._calculate_depth(definition)
        content_types = self._extract_content_types(definition)
        
        # Store pattern information
        self.patterns[pattern_signature].append({
            'location': location,
            'kanji': kanji,
            'definition': definition,
            'depth': depth,
            'content_types': content_types
        })
        
        # Update statistics
        self.structure_depths[depth] += 1
        for content_type in content_types:
            self.content_types[content_type] += 1
        
        # Store sample data for each pattern (max 3 samples)
        if pattern_signature not in self.sample_data:
            self.sample_data[pattern_signature] = []
        if len(self.sample_data[pattern_signature]) < 3:
            self.sample_data[pattern_signature].append({
                'kanji': kanji,
                'definition': definition,
                'location': location
            })
    
    def _generate_pattern_signature(self, data, path=""):
        """Generate pattern signature for any data structure"""
        if isinstance(data, dict):
            if 'content' in data:
                content = data['content']
                if isinstance(content, dict):
                    return self._generate_pattern_signature(content, path + "dict->")
                elif isinstance(content, list):
                    if len(content) > 0:
                        return self._generate_pattern_signature(content[0], path + "dict->list->")
                    else:
                        return path + "dict->list_empty"
                else:
                    return path + "dict->primitive"
            else:
                # Check for other important keys
                keys = list(data.keys())
                if 'data' in data:
                    return path + "dict->data_only"
                else:
                    return path + f"dict->keys_{len(keys)}"
        elif isinstance(data, list):
            if len(data) > 0:
                return self._generate_pattern_signature(data[0], path + "list->")
            else:
                return path + "list_empty"
        else:
            return path + f"primitive_{type(data).__name__}"
    
    def _calculate_depth(self, data, current_depth=0):
        """Calculate maximum nesting depth"""
        if current_depth > 20:  # Prevent infinite recursion
            return current_depth
            
        if isinstance(data, dict):
            max_depth = current_depth
            for value in data.values():
                depth = self._calculate_depth(value, current_depth + 1)
                max_depth = max(max_depth, depth)
            return max_depth
        elif isinstance(data, list):
            max_depth = current_depth
            for item in data:
                depth = self._calculate_depth(item, current_depth + 1)
                max_depth = max(max_depth, depth)
            return max_depth
        else:
            return current_depth
    
    def _extract_content_types(self, data):
        """Extract all content types from nested structure"""
        content_types = set()
        
        def traverse(obj):
            if isinstance(obj, dict):
                if 'data' in obj and isinstance(obj['data'], dict):
                    if 'content' in obj['data']:
                        content_types.add(obj['data']['content'])
                
                for value in obj.values():
                    traverse(value)
            elif isinstance(obj, list):
                for item in obj:
                    traverse(item)
        
        traverse(data)
        return list(content_types)
    
    def _generate_analysis_report(self):
        """Generate comprehensive analysis report"""
        report = {
            'summary': {
                'total_patterns': len(self.patterns),
                'total_content_types': len(self.content_types),
                'max_depth': max(self.structure_depths.keys()) if self.structure_depths else 0,
                'min_depth': min(self.structure_depths.keys()) if self.structure_depths else 0
            },
            'patterns': {},
            'content_types': dict(self.content_types),
            'depth_distribution': dict(self.structure_depths),
            'sample_data': self.sample_data
        }
        
        # Detailed pattern analysis
        for pattern, examples in self.patterns.items():
            report['patterns'][pattern] = {
                'count': len(examples),
                'sample_kanji': [ex['kanji'] for ex in examples[:5]],
                'avg_depth': sum(ex['depth'] for ex in examples) / len(examples),
                'content_types': list(set().union(*[ex['content_types'] for ex in examples]))
            }
        
        return report
    
    def save_analysis(self, filename="pattern_analysis.json"):
        """Save analysis results to file"""
        report = self._generate_analysis_report()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Analysis saved to {filename}")
        return report
    
    def print_summary(self):
        """Print a summary of the analysis"""
        report = self._generate_analysis_report()
        
        print("\n" + "="*60)
        print("📊 JMDICT PATTERN ANALYSIS SUMMARY")
        print("="*60)
        
        print(f"Total unique patterns found: {report['summary']['total_patterns']}")
        print(f"Total content types: {report['summary']['total_content_types']}")
        print(f"Depth range: {report['summary']['min_depth']} - {report['summary']['max_depth']}")
        
        print("\n🏷️  TOP CONTENT TYPES:")
        sorted_types = sorted(report['content_types'].items(), key=lambda x: x[1], reverse=True)
        for content_type, count in sorted_types[:10]:
            print(f"   {content_type}: {count:,}")
        
        print("\n📈 PATTERN FREQUENCY (Top 15):")
        sorted_patterns = sorted(report['patterns'].items(), key=lambda x: x[1]['count'], reverse=True)
        for pattern, data in sorted_patterns[:15]:
            print(f"   {pattern}: {data['count']:,} examples")
            print(f"      Sample kanji: {', '.join(data['sample_kanji'][:3])}")
        
        print("\n🔍 DEPTH DISTRIBUTION:")
        for depth in sorted(report['depth_distribution'].keys()):
            count = report['depth_distribution'][depth]
            print(f"   Depth {depth}: {count:,} entries")
        
        return report

if __name__ == "__main__":
    analyzer = JMdictPatternAnalyzer()
    
    # Run comprehensive analysis
    report = analyzer.analyze_all_term_banks()
    
    # Print summary
    analyzer.print_summary()
    
    # Save detailed results
    analyzer.save_analysis("jmdict_pattern_analysis.json")
    
    print("\n✅ Pattern analysis complete!")