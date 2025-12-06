#!/usr/bin/env python3
"""
Simple Chapter Polisher (No Scraping)
-------------------------------------
If you already have the raw chapter text (copy-pasted from a website),
this script will polish it using Claude.

Usage:
    1. Put your raw chapter text in a .txt file
    2. Run: python simple_polish.py input.txt output.txt
    
Or in interactive mode:
    python simple_polish.py --interactive
"""

import os
import sys

try:
    import anthropic
except ImportError:
    print("Please install anthropic: pip install anthropic")
    sys.exit(1)

POLISH_PROMPT = """You are a skilled literary editor improving a machine-translated Chinese web novel. 
The original novel "Nightfall" (将夜) by Mao Ni is known for its sophisticated prose and philosophical depth.

Polish this chapter translation to:
1. Fix awkward phrasing and grammar while preserving meaning
2. Improve flow and readability 
3. Keep the literary tone - this is a serious cultivation/fantasy novel
4. Preserve Chinese names, titles, and cultural terms
5. Fix obvious translation errors or nonsensical sentences
6. Keep dialogue natural but period-appropriate

Return ONLY the polished text.

---
TEXT TO POLISH:

{text}
"""


def polish(text: str) -> str:
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        print("Error: Set ANTHROPIC_API_KEY environment variable")
        sys.exit(1)
    
    client = anthropic.Anthropic(api_key=api_key)
    
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=8000,
        messages=[
            {"role": "user", "content": POLISH_PROMPT.format(text=text)}
        ]
    )
    
    return message.content[0].text


def main():
    if '--interactive' in sys.argv:
        print("Paste your chapter text below. End with Ctrl+D (Unix) or Ctrl+Z (Windows):")
        print("-" * 40)
        text = sys.stdin.read()
        print("-" * 40)
        print("\nPolishing...\n")
        result = polish(text)
        print("=" * 40)
        print("POLISHED VERSION:")
        print("=" * 40)
        print(result)
    
    elif len(sys.argv) >= 2:
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) >= 3 else input_file.replace('.txt', '_polished.txt')
        
        with open(input_file, 'r', encoding='utf-8') as f:
            text = f.read()
        
        print(f"Polishing {input_file}...")
        result = polish(text)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(result)
        
        print(f"Saved to {output_file}")
    
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
