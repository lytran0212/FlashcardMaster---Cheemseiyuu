#!/usr/bin/env python3
"""
Definition Formatter - Format grouped definitions for display
Provides clean, readable formatting for grouped definitions from Option B
"""

def format_grouped_definitions(grouped_definitions, format_type='html'):
    """
    Format grouped definitions for display
    
    Args:
        grouped_definitions: List of grouped definition objects from Option B
        format_type: 'html', 'text', or 'markdown'
    
    Returns:
        Formatted string ready for display
    """
    
    if not grouped_definitions:
        return ""
    
    if format_type == 'html':
        return _format_html(grouped_definitions)
    elif format_type == 'markdown':
        return _format_markdown(grouped_definitions)
    else:
        return _format_text(grouped_definitions)

def _format_html(grouped_definitions):
    """Format as HTML for web display"""
    html_parts = []
    
    for group in grouped_definitions:
        if group.get('entry_type') == 'primary':
            # Primary meanings section
            html_parts.append(f'<div class="primary-meanings">')
            html_parts.append(f'<h4 class="primary-header">{group.get("label", "Primary meanings")}</h4>')
            html_parts.append(f'<ul class="definition-list primary">')
            
            for definition in group.get('definitions', []):
                html_parts.append(f'<li class="definition-item primary">{definition}</li>')
            
            html_parts.append('</ul>')
            html_parts.append('</div>')
            
        elif group.get('entry_type') == 'other_header':
            # Other meanings section
            html_parts.append(f'<div class="other-meanings">')
            html_parts.append(f'<h4 class="secondary-header">{group.get("label", "Other meanings")}</h4>')
            
            for entry in group.get('entries', []):
                kanji = entry.get('kanji', '')
                definitions = entry.get('definitions', [])
                
                html_parts.append(f'<div class="entry-group">')
                html_parts.append(f'<h5 class="entry-kanji">{kanji}:</h5>')
                html_parts.append(f'<ul class="definition-list secondary">')
                
                for definition in definitions:
                    html_parts.append(f'<li class="definition-item secondary">{definition}</li>')
                
                html_parts.append('</ul>')
                html_parts.append('</div>')
            
            html_parts.append('</div>')
    
    return '\n'.join(html_parts)

def _format_markdown(grouped_definitions):
    """Format as Markdown"""
    md_parts = []
    
    for group in grouped_definitions:
        if group.get('entry_type') == 'primary':
            # Primary meanings section
            md_parts.append(f"### {group.get('label', 'Primary meanings')}")
            md_parts.append("")
            
            for definition in group.get('definitions', []):
                md_parts.append(f"• **{definition}**")
            
            md_parts.append("")
            
        elif group.get('entry_type') == 'other_header':
            # Other meanings section
            md_parts.append(f"### {group.get('label', 'Other meanings')}")
            md_parts.append("")
            
            for entry in group.get('entries', []):
                kanji = entry.get('kanji', '')
                definitions = entry.get('definitions', [])
                
                md_parts.append(f"**{kanji}:**")
                for definition in definitions:
                    md_parts.append(f"  • {definition}")
                md_parts.append("")
    
    return '\n'.join(md_parts)

def _format_text(grouped_definitions):
    """Format as plain text"""
    text_parts = []
    
    for group in grouped_definitions:
        if group.get('entry_type') == 'primary':
            # Primary meanings section
            text_parts.append(f"🔹 {group.get('label', 'Primary meanings')}")
            
            for definition in group.get('definitions', []):
                text_parts.append(f"  • {definition}")
            
            text_parts.append("")
            
        elif group.get('entry_type') == 'other_header':
            # Other meanings section
            text_parts.append(f"🔸 {group.get('label', 'Other meanings')}")
            
            for entry in group.get('entries', []):
                kanji = entry.get('kanji', '')
                definitions = entry.get('definitions', [])
                
                text_parts.append(f"  {kanji}:")
                for definition in definitions:
                    text_parts.append(f"    • {definition}")
            
            text_parts.append("")
    
    return '\n'.join(text_parts)

def format_compact_display(grouped_definitions):
    """
    Create a compact single-line display for UI space constraints
    Shows primary first, then indicates additional meanings
    """
    if not grouped_definitions:
        return ""
    
    # Get primary definitions
    primary_defs = []
    other_count = 0
    
    for group in grouped_definitions:
        if group.get('entry_type') == 'primary':
            primary_defs = group.get('definitions', [])
        elif group.get('entry_type') == 'other_header':
            other_count = len(group.get('entries', []))
    
    # Format primary definitions (limit to 2 for space)
    display_parts = []
    if primary_defs:
        main_defs = primary_defs[:2]  # Show first 2 primary definitions
        display_parts.append(", ".join(main_defs))
        
        # Add indicator for more primary definitions
        if len(primary_defs) > 2:
            display_parts.append(f"(+{len(primary_defs) - 2} more)")
    
    # Add indicator for other meanings
    if other_count > 0:
        display_parts.append(f"[+{other_count} other {'meaning' if other_count == 1 else 'meanings'}]")
    
    return " ".join(display_parts)

def get_primary_definition(grouped_definitions):
    """
    Get the first primary definition for quick reference
    Useful for tooltips or preview displays
    """
    for group in grouped_definitions:
        if group.get('entry_type') == 'primary':
            definitions = group.get('definitions', [])
            if definitions:
                return definitions[0]
    return ""

# CSS styles for HTML formatting
HTML_STYLES = """
<style>
.primary-meanings {
    margin-bottom: 15px;
    padding: 10px;
    background-color: #f8f9fa;
    border-left: 4px solid #007bff;
    border-radius: 4px;
}

.other-meanings {
    margin-bottom: 15px;
    padding: 10px;
    background-color: #f5f5f5;
    border-left: 4px solid #6c757d;
    border-radius: 4px;
}

.primary-header {
    color: #007bff;
    margin: 0 0 8px 0;
    font-size: 14px;
    font-weight: bold;
}

.secondary-header {
    color: #6c757d;
    margin: 0 0 8px 0;
    font-size: 14px;
    font-weight: bold;
}

.definition-list {
    margin: 0;
    padding-left: 20px;
}

.definition-list.primary {
    list-style-type: circle;
}

.definition-list.secondary {
    list-style-type: disc;
}

.definition-item {
    margin-bottom: 4px;
    line-height: 1.4;
}

.definition-item.primary {
    font-weight: 500;
    color: #333;
}

.definition-item.secondary {
    color: #666;
}

.entry-group {
    margin-bottom: 8px;
}

.entry-kanji {
    margin: 0 0 4px 0;
    font-size: 13px;
    font-weight: bold;
    color: #495057;
}
</style>
"""

if __name__ == "__main__":
    # Test the formatter
    print("🎨 Testing Definition Formatter")
    print("=" * 40)
    
    # Sample grouped definitions (from Option B)
    sample_grouped = [
        {
            'entry_type': 'primary',
            'kanji': '物',
            'kana': 'もの',
            'definitions': ['thing', 'object', 'substance', "one's possessions"],
            'label': 'Primary meanings (物)'
        },
        {
            'entry_type': 'other_header',
            'entries': [
                {
                    'entry_type': 'secondary',
                    'kanji': '者',
                    'kana': 'もの',
                    'definitions': ['person', 'someone who does'],
                    'label': '者'
                }
            ],
            'label': 'Other meanings (1 more entry)'
        }
    ]
    
    print("📝 Text Format:")
    print(format_grouped_definitions(sample_grouped, 'text'))
    print()
    
    print("📋 Markdown Format:")
    print(format_grouped_definitions(sample_grouped, 'markdown'))
    print()
    
    print("🏷️ Compact Display:")
    print(format_compact_display(sample_grouped))
    print()
    
    print("💡 Primary Definition:")
    print(get_primary_definition(sample_grouped))
    print()
    
    print("🎉 Formatter test completed!")