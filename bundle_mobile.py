#!/usr/bin/env python3
"""
Bundle polished chapters into a single mobile-friendly HTML file.
Run this after polishing is complete (or with whatever chapters are ready).

Usage:
    python bundle_mobile.py
    python bundle_mobile.py --start 181 --end 500
"""

import os
import re
import json
import argparse
from pathlib import Path

def parse_chapter(filepath):
    """Parse a chapter file and return title + HTML content."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Normalize line endings
    content = content.replace('\r\n', '\n').replace('\r', '\n')

    lines = content.strip().split('\n')
    title = ''
    body_lines = []

    # Extract title from first line if it starts with #
    if lines and lines[0].startswith('#'):
        title = re.sub(r'^#+\s*', '', lines[0]).strip()
        body_lines = lines[1:]
    else:
        # Try to get chapter number from filename
        match = re.search(r'(\d+)', filepath.name)
        num = match.group(1) if match else '?'
        title = f'Chapter {num}'
        body_lines = lines

    # Convert to paragraphs
    body = '\n'.join(body_lines).strip()
    paragraphs = re.split(r'\n\n+', body)

    html_paragraphs = []
    for p in paragraphs:
        p = p.strip()
        if p:
            # Replace single newlines with spaces, escape HTML
            p = p.replace('\n', ' ')
            p = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            html_paragraphs.append(f'<p>{p}</p>')

    return {
        'title': title,
        'content': '\n'.join(html_paragraphs)
    }


def main():
    parser = argparse.ArgumentParser(description='Bundle chapters into mobile reader')
    parser.add_argument('--start', type=int, default=1, help='Starting chapter')
    parser.add_argument('--end', type=int, default=9999, help='Ending chapter')
    parser.add_argument('--output', type=str, default='nightfall_mobile.html', help='Output filename')
    args = parser.parse_args()

    script_dir = Path(__file__).parent
    polished_dir = script_dir / 'nightfall_chapters' / 'polished'
    template_file = script_dir / 'mobile_reader.html'
    output_file = script_dir / args.output

    if not polished_dir.exists():
        print(f"Error: Polished chapters directory not found: {polished_dir}")
        return

    if not template_file.exists():
        print(f"Error: Template file not found: {template_file}")
        return

    # Find all polished chapter files
    chapter_files = sorted(polished_dir.glob('polished_chapter_*.txt'))

    # Filter by range
    chapters = []
    for filepath in chapter_files:
        match = re.search(r'(\d+)', filepath.name)
        if match:
            num = int(match.group(1))
            if args.start <= num <= args.end:
                chapters.append((num, filepath))

    chapters.sort(key=lambda x: x[0])

    if not chapters:
        print(f"No chapters found in range {args.start}-{args.end}")
        return

    print(f"Bundling {len(chapters)} chapters ({chapters[0][0]} to {chapters[-1][0]})...")

    # Parse all chapters
    chapter_data = []
    for num, filepath in chapters:
        try:
            data = parse_chapter(filepath)
            chapter_data.append(data)
            print(f"  Added: {data['title'][:50]}...")
        except Exception as e:
            print(f"  Error parsing {filepath}: {e}")

    # Read template
    with open(template_file, 'r', encoding='utf-8') as f:
        template = f.read()

    # Embed chapters as JSON
    chapters_json = json.dumps(chapter_data, ensure_ascii=False)

    # Replace the empty CHAPTERS array in the first script
    output = template.replace(
        'window.CHAPTERS = [];',
        f'window.CHAPTERS = {chapters_json};'
    )

    # Write output
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(output)

    file_size = output_file.stat().st_size / (1024 * 1024)
    print(f"\nCreated: {output_file}")
    print(f"Size: {file_size:.1f} MB")
    print(f"Chapters: {len(chapter_data)}")
    print(f"\nTransfer this file to your phone and open it in a browser.")


if __name__ == '__main__':
    main()
