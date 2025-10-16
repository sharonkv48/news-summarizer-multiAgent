#!/usr/bin/env python3
"""
Script to remove emojis from all Python files
"""

import os
import re

def remove_emojis_from_file(filepath):
    """Remove emojis from a Python file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace common emojis with text equivalents
    replacements = {
        '✅': '[OK]',
        '❌': '[ERROR]',
        '🚀': '[START]',
        '🎯': '[TARGET]',
        '🔄': '[RETRY]',
        '📰': '[NEWS]',
        '📦': '[CACHE]',
        '🔧': '[PROCESS]',
        '📝': '[SUMMARY]',
        '⚖️': '[BIAS]',
        '🎨': '[NEWSLETTER]',
        '🎉': '[SUCCESS]',
        '🔍': '[VALIDATE]',
        '📊': '[METRICS]',
        '📋': '[BRIEFS]',
        '📡': '[FETCH]',
        '🕸️': '[GRAPH]',
        '🐛': '[DEBUG]',
        '🛠️': '[FIX]',
        '📁': '[DIR]',
        '⚠️': '[WARNING]'
    }
    
    new_content = content
    for emoji, replacement in replacements.items():
        new_content = new_content.replace(emoji, replacement)
    
    if new_content != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Updated: {filepath}")
        return True
    return False

def process_directory(directory):
    """Process all Python files in directory"""
    updated_files = []
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                if remove_emojis_from_file(filepath):
                    updated_files.append(filepath)
    
    return updated_files

if __name__ == "__main__":
    print("Removing emojis from Python files...")
    updated = process_directory('app')
    print(f"Updated {len(updated)} files")