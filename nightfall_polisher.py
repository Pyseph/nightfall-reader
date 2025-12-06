#!/usr/bin/env python3
"""
Nightfall Novel Scraper & Translation Polisher
----------------------------------------------
Scrapes chapters from freewebnovel.com and uses Claude API to polish the translation.

Requirements:
    pip install requests beautifulsoup4 anthropic

Usage:
    python nightfall_polisher.py --start 181 --end 1119 --workers 20
"""

import requests
from bs4 import BeautifulSoup
import time
import os
import argparse
import re
import sys
import threading
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# Optional: for AI polishing
try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False
    print("Note: anthropic package not installed. Polishing disabled.")
    print("Install with: pip install anthropic")

BASE_URL = "https://freewebnovel.com"
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")  # Set via environment variable
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}

POLISH_PROMPT = """You are a skilled literary editor improving a machine-translated Chinese web novel.
The original novel "Nightfall" (将夜) by Mao Ni is known for its sophisticated prose and philosophical depth.

Polish this chapter translation:
1. Fix awkward phrasing and grammar while preserving meaning
2. Improve flow and readability
3. Keep the literary tone - serious cultivation/fantasy novel
4. Preserve Chinese names, titles, and cultural terms (don't westernize)
5. Fix obvious translation errors or nonsensical sentences
6. Keep dialogue natural but period-appropriate

CRITICAL RULES:
- Output the COMPLETE polished chapter - every single paragraph
- Do NOT skip, summarize, or abbreviate any content
- Do NOT add meta-commentary like "[rest of chapter...]" or explanations
- Do NOT truncate - polish ALL text from start to finish
- Output ONLY the polished text, nothing else

---
CHAPTER:

{chapter_text}
"""

# Thread-safe logging
LOG_FILE = None
LOG_LOCK = threading.Lock()
STATS_LOCK = threading.Lock()
completed_count = 0
failed_count = 0
total_count = 0
start_time = None


def log_progress(message, level="INFO"):
    """Thread-safe timestamped log message."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {level}: {message}"
    with LOG_LOCK:
        print(line)
        sys.stdout.flush()
        if LOG_FILE:
            with open(LOG_FILE, 'a', encoding='utf-8') as f:
                f.write(line + "\n")


def get_chapter_list():
    """Fetch the list of all chapter URLs from the novel's main page."""
    url = f"{BASE_URL}/nightfall.html"
    log_progress(f"Fetching chapter list from {url}...")

    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, 'html.parser')

    chapters = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        if '/nightfall/chapter-' in href:
            match = re.search(r'chapter-(\d+)', href)
            if match:
                num = int(match.group(1))
                full_url = BASE_URL + href if href.startswith('/') else href
                title = a.get_text(strip=True)
                chapters.append({
                    'number': num,
                    'url': full_url,
                    'title': title
                })

    seen = set()
    unique_chapters = []
    for ch in chapters:
        if ch['number'] not in seen:
            seen.add(ch['number'])
            unique_chapters.append(ch)

    unique_chapters.sort(key=lambda x: x['number'])
    log_progress(f"Found {len(unique_chapters)} chapters")
    return unique_chapters


def get_chapter_content(url):
    """Fetch the content of a single chapter."""
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, 'html.parser')

    content_div = (
        soup.find('div', class_='chapter-content') or
        soup.find('div', class_='txt') or
        soup.find('div', id='chapter-content') or
        soup.find('article')
    )

    if not content_div:
        all_divs = soup.find_all('div')
        content_div = max(all_divs, key=lambda d: len(d.get_text()), default=None)

    if content_div:
        paragraphs = content_div.find_all('p')
        if paragraphs:
            text = '\n\n'.join(
                p.get_text(strip=True)
                for p in paragraphs
                if p.get_text(strip=True) and 'find any errors' not in p.get_text().lower()
            )
        else:
            text = content_div.get_text('\n\n', strip=True)

        text = re.sub(r'If you find any errors.*?fix it as soon as possible\.?', '', text, flags=re.IGNORECASE|re.DOTALL)
        text = re.sub(r'Tip: You can use.*?between chapters\.?', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\n{3,}', '\n\n', text)

        return text.strip()

    return None


def polish_with_claude(text, chapter_num=None):
    """Use Claude API to polish the translation."""
    if not HAS_ANTHROPIC:
        return text

    api_key = API_KEY
    if not api_key:
        return text

    client = anthropic.Anthropic(api_key=api_key)
    max_chars = 15000

    if len(text) <= max_chars:
        chunks = [text]
    else:
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = []
        current_len = 0

        for para in paragraphs:
            if current_len + len(para) > max_chars:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_len = len(para)
            else:
                current_chunk.append(para)
                current_len += len(para)

        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))

    polished_chunks = []
    for i, chunk in enumerate(chunks):
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=8000,
            messages=[
                {"role": "user", "content": POLISH_PROMPT.format(chapter_text=chunk)}
            ]
        )
        polished_chunks.append(message.content[0].text)

        if i < len(chunks) - 1:
            time.sleep(0.5)

    return '\n\n'.join(polished_chunks)


def save_chapter(output_dir, chapter_num, title, content, polished=False):
    """Save a chapter to a file."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    prefix = "polished_" if polished else ""
    filename = f"{prefix}chapter_{chapter_num:04d}.txt"
    filepath = output_dir / filename

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# {title}\n\n")
        f.write(content)

    return filepath


def process_chapter(ch, output_dir, no_polish=False):
    """Process a single chapter - fetch, polish, save."""
    global completed_count, failed_count

    chapter_start = time.time()
    ch_num = ch['number']

    try:
        # Fetch
        content = get_chapter_content(ch['url'])
        if not content:
            log_progress(f"Ch.{ch_num}: Could not extract content", "ERROR")
            with STATS_LOCK:
                failed_count += 1
            return False

        # Save raw
        save_chapter(output_dir + '/raw', ch_num, ch['title'], content, polished=False)

        # Polish
        if not no_polish:
            polished = polish_with_claude(content, chapter_num=ch_num)
            save_chapter(output_dir + '/polished', ch_num, ch['title'], polished, polished=True)

        elapsed = time.time() - chapter_start

        with STATS_LOCK:
            completed_count += 1
            done = completed_count
            remaining = total_count - done

            if start_time and done > 0:
                total_elapsed = time.time() - start_time
                avg_time = total_elapsed / done
                eta_seconds = avg_time * remaining
                eta_min = int(eta_seconds // 60)
                eta_sec = int(eta_seconds % 60)
                eta_str = f"ETA: {eta_min}m {eta_sec}s"
            else:
                eta_str = ""

        log_progress(f"Ch.{ch_num}: DONE in {elapsed:.1f}s | {done}/{total_count} complete | {eta_str}")
        return True

    except Exception as e:
        log_progress(f"Ch.{ch_num}: {e}", "ERROR")
        with STATS_LOCK:
            failed_count += 1
        return False


def main():
    global LOG_FILE, completed_count, failed_count, total_count, start_time

    parser = argparse.ArgumentParser(description='Scrape and polish Nightfall novel chapters')
    parser.add_argument('--start', type=int, default=1, help='Starting chapter number')
    parser.add_argument('--end', type=int, default=10, help='Ending chapter number')
    parser.add_argument('--output', type=str, default='./nightfall_chapters', help='Output directory')
    parser.add_argument('--no-polish', action='store_true', help='Skip AI polishing, just scrape')
    parser.add_argument('--workers', type=int, default=10, help='Number of parallel workers (default: 10)')

    args = parser.parse_args()

    # Set up log file
    LOG_FILE = Path(args.output) / "progress.log"
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"=== Nightfall Polisher Log - Started {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===\n")
        f.write(f"=== Workers: {args.workers} | Chapters: {args.start}-{args.end} ===\n\n")

    print("=" * 60)
    print("Nightfall Novel Scraper & Polisher (PARALLEL)")
    print("=" * 60)
    print(f"\n>>> View progress: {LOG_FILE}\n")

    # Get chapter list
    chapters = get_chapter_list()
    chapters = [ch for ch in chapters if args.start <= ch['number'] <= args.end]

    if not chapters:
        print(f"No chapters found in range {args.start}-{args.end}")
        return

    total_count = len(chapters)
    completed_count = 0
    failed_count = 0

    print(f"\nProcessing {total_count} chapters with {args.workers} parallel workers")
    print(f"Output directory: {args.output}")
    print(f"Polishing: {'No' if args.no_polish else 'Yes'}")
    print()

    start_time = time.time()

    # Process in parallel
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(process_chapter, ch, args.output, args.no_polish): ch
            for ch in chapters
        }

        try:
            for future in as_completed(futures):
                pass  # Results logged in process_chapter
        except KeyboardInterrupt:
            print("\n\nStopping... waiting for current tasks to finish...")
            executor.shutdown(wait=False, cancel_futures=True)

    total_time = time.time() - start_time
    total_min = int(total_time // 60)
    total_sec = int(total_time % 60)

    print("\n" + "=" * 60)
    log_progress(f"COMPLETE! {completed_count}/{total_count} chapters, {failed_count} failed, {total_min}m {total_sec}s")
    print("=" * 60)


if __name__ == '__main__':
    main()
