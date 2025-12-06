#!/usr/bin/env python3
"""
Nightfall Reader - Web Server for Railway deployment.

Serves the reader app and chapters via API for fast loading.
"""

import os
import re
import json
from pathlib import Path
from flask import Flask, jsonify, send_from_directory, send_file

app = Flask(__name__, static_folder='static')

# Get the base directory
BASE_DIR = Path(__file__).parent
CHAPTERS_DIR = BASE_DIR / 'nightfall_chapters' / 'polished'

# Cache parsed chapters in memory
_chapters_cache = None


def parse_chapter(filepath):
    """Parse a chapter file and return title + content."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    content = content.replace('\r\n', '\n').replace('\r', '\n')
    lines = content.strip().split('\n')
    title = ''
    body_lines = []

    if lines and lines[0].startswith('#'):
        title = re.sub(r'^#+\s*', '', lines[0]).strip()
        body_lines = lines[1:]
    else:
        match = re.search(r'(\d+)', filepath.name)
        num = match.group(1) if match else '?'
        title = f'Chapter {num}'
        body_lines = lines

    body = '\n'.join(body_lines).strip()
    paragraphs = re.split(r'\n\n+', body)

    html_paragraphs = []
    for p in paragraphs:
        p = p.strip()
        if p:
            p = p.replace('\n', ' ')
            p = p.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            html_paragraphs.append(f'<p>{p}</p>')

    return {
        'title': title,
        'content': '\n'.join(html_paragraphs)
    }


def load_chapters():
    """Load and cache all chapters."""
    global _chapters_cache
    
    if _chapters_cache is not None:
        return _chapters_cache

    chapters = []
    chapter_files = sorted(CHAPTERS_DIR.glob('polished_chapter_*.txt'))

    for filepath in chapter_files:
        try:
            data = parse_chapter(filepath)
            chapters.append(data)
        except Exception as e:
            print(f"Error parsing {filepath}: {e}")

    _chapters_cache = chapters
    print(f"Loaded {len(chapters)} chapters")
    return chapters


@app.route('/')
def index():
    """Serve the main reader app."""
    return send_file(BASE_DIR / 'reader.html')


@app.route('/api/chapters')
def get_chapters_list():
    """Get list of all chapters (titles only for sidebar)."""
    chapters = load_chapters()
    # Return only titles for the chapter list (lightweight)
    titles = [{'index': i, 'title': ch['title']} for i, ch in enumerate(chapters)]
    return jsonify({
        'total': len(chapters),
        'chapters': titles
    })


@app.route('/api/chapter/<int:index>')
def get_chapter(index):
    """Get a single chapter by index."""
    chapters = load_chapters()
    
    if index < 0 or index >= len(chapters):
        return jsonify({'error': 'Chapter not found'}), 404
    
    return jsonify({
        'index': index,
        'total': len(chapters),
        **chapters[index]
    })


@app.route('/health')
def health():
    """Health check endpoint for Railway."""
    chapters = load_chapters()
    return jsonify({
        'status': 'ok',
        'chapters_loaded': len(chapters)
    })


if __name__ == '__main__':
    # Pre-load chapters on startup
    load_chapters()
    
    # Get port from environment (Railway sets this)
    port = int(os.environ.get('PORT', 8000))
    
    print(f"Starting Nightfall Reader on port {port}")
    app.run(host='0.0.0.0', port=port)


