"""
YouTube Data Fetcher for analyzing-content skill.
Loads API key securely from config/credentials/.env (agent-protected directory).
Never prints the API key to stdout/stderr.

Outputs JSON with: metadata (title, channel, duration, format_type), transcript.
format_type is "short" (<=60s) or "long_form" (>60s).
"""

import os
import sys
import json
import re
import argparse
from urllib.parse import urlparse, parse_qs
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from youtube_transcript_api import YouTubeTranscriptApi

# ── Secure credential loading ──────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(SCRIPT_DIR, "..", "..", "..", "config", "credentials", ".env")
_active_key = None

def load_api_key():
    global _active_key
    env_path = os.path.normpath(ENV_PATH)
    if not os.path.exists(env_path):
        return None
    with open(env_path, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("YOUTUBE_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
                _active_key = key
                return key
    return None

def _sanitize(text):
    if _active_key and _active_key in str(text):
        return str(text).replace(_active_key, "[REDACTED]")
    return str(text)

# ── Duration parsing ───────────────────────────────────────────────
def parse_iso8601_duration(duration_str):
    """Parse ISO 8601 duration (PT1H2M3S) to total seconds."""
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration_str)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds

def format_duration(total_seconds):
    """Format seconds as MM:SS or H:MM:SS."""
    if total_seconds >= 3600:
        h = total_seconds // 3600
        m = (total_seconds % 3600) // 60
        s = total_seconds % 60
        return f"{h}:{m:02d}:{s:02d}"
    m = total_seconds // 60
    s = total_seconds % 60
    return f"{m:02d}:{s:02d}"

# ── Video ID extraction ────────────────────────────────────────────
def get_video_id(input_str):
    parsed = urlparse(input_str)
    if parsed.netloc in ['www.youtube.com', 'youtube.com']:
        if parsed.path == '/watch':
            return parse_qs(parsed.query).get('v', [None])[0]
        if parsed.path.startswith('/shorts/'):
            return parsed.path.split('/')[2]
    if parsed.netloc == 'youtu.be':
        return parsed.path[1:]
    if len(input_str) == 11 and ' ' not in input_str:
        return input_str
    return None

# ── Video details (duration, views, etc.) ──────────────────────────
def get_video_details(video_id, api_key):
    """Fetch video metadata including duration and view count."""
    if not api_key:
        return None
    try:
        youtube = build('youtube', 'v3', developerKey=api_key)
        data = youtube.videos().list(
            part='snippet,contentDetails,statistics',
            id=video_id
        ).execute()
        if not data.get('items'):
            return None
        v = data['items'][0]
        duration_iso = v['contentDetails'].get('duration', 'PT0S')
        duration_seconds = parse_iso8601_duration(duration_iso)
        return {
            'title': v['snippet']['title'],
            'channel': v['snippet']['channelTitle'],
            'published': v['snippet']['publishedAt'],
            'duration_iso': duration_iso,
            'duration_seconds': duration_seconds,
            'duration_formatted': format_duration(duration_seconds),
            'format_type': 'short' if duration_seconds <= 60 else 'long_form',
            'view_count': v['statistics'].get('viewCount', 'N/A'),
            'like_count': v['statistics'].get('likeCount', 'N/A'),
            'comment_count': v['statistics'].get('commentCount', 'N/A'),
            'url': f"https://www.youtube.com/watch?v={video_id}"
        }
    except HttpError as e:
        return None

# ── YouTube Data API calls ─────────────────────────────────────────
def get_latest_video_from_channel(channel_handle, api_key):
    try:
        youtube = build('youtube', 'v3', developerKey=api_key)
        handle = channel_handle.lstrip('@')
        ch_data = youtube.channels().list(part='contentDetails,snippet', forHandle=handle).execute()
        if not ch_data.get('items'):
            ch_data = youtube.channels().list(part='contentDetails,snippet', forUsername=handle).execute()
        if not ch_data.get('items'):
            return None, f"Could not resolve channel: {channel_handle}"
        
        channel_title = ch_data['items'][0]['snippet']['title']
        playlist_id = ch_data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        
        pl_data = youtube.playlistItems().list(
            part='snippet', playlistId=playlist_id, maxResults=1
        ).execute()
        
        if not pl_data.get('items'):
            return None, "No videos found in channel."
        
        item = pl_data['items'][0]['snippet']
        video_id = item['resourceId']['videoId']
        
        # Enrich with full video details
        details = get_video_details(video_id, api_key)
        if details:
            return {
                'id': video_id,
                **details
            }, None
        
        return {
            'id': video_id,
            'title': item['title'],
            'channel': channel_title,
            'published': item['publishedAt'],
            'url': f"https://www.youtube.com/watch?v={video_id}",
            'format_type': 'unknown',
            'duration_formatted': 'unknown'
        }, None
    except HttpError as e:
        return None, f"YouTube API Error: {_sanitize(str(e))}"

def search_video(query, api_key):
    try:
        youtube = build('youtube', 'v3', developerKey=api_key)
        request = youtube.search().list(
            part='snippet', q=query, type='video', order='date', maxResults=1
        )
        response = request.execute()
        if not response['items']:
            return None, "No videos found for query."
        item = response['items'][0]
        video_id = item['id']['videoId']
        
        # Enrich with full video details
        details = get_video_details(video_id, api_key)
        if details:
            return {'id': video_id, **details}, None
        
        return {
            'id': video_id,
            'title': item['snippet']['title'],
            'channel': item['snippet']['channelTitle'],
            'format_type': 'unknown',
            'duration_formatted': 'unknown'
        }, None
    except HttpError as e:
        return None, f"YouTube API Error: {_sanitize(str(e))}"

# ── Transcript fetching ────────────────────────────────────────────
def get_transcript(video_id):
    try:
        ytt = YouTubeTranscriptApi()
        transcript = ytt.fetch(video_id)
        formatted = []
        full_text = []
        
        for entry in transcript:
            time = entry.start
            minutes = int(time // 60)
            seconds = int(time % 60)
            timestamp = f"[{minutes:02d}:{seconds:02d}]"
            text = entry.text
            formatted.append(f"{timestamp} {text}")
            full_text.append(text)
            
        return "\n".join(formatted), " ".join(full_text), None
    except Exception as e:
        return None, None, f"Transcript Error: {_sanitize(str(e))}"

# ── Main ───────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description='Fetch YouTube Data & Transcripts')
    parser.add_argument('--input', required=True, help='Video URL, Video ID, or Search Query')
    parser.add_argument('--channel', help='Channel handle (e.g., @MrBeast) to get latest video from')
    args = parser.parse_args()

    api_key = load_api_key()

    # Mode 1: Get latest video from a channel
    if args.channel:
        if not api_key:
            print(json.dumps({'error': 'API key not found in config/credentials/.env.'}))
            sys.exit(1)
        video_info, error = get_latest_video_from_channel(args.channel, api_key)
        if error:
            print(json.dumps({'error': error}))
            sys.exit(1)
        video_id = video_info['id']
        metadata = video_info
    else:
        # Mode 2: Direct URL/ID
        video_id = get_video_id(args.input)
        metadata = {'id': video_id, 'title': 'Unknown', 'channel': 'Unknown', 'format_type': 'unknown'}

        # Enrich with details if we have API key
        if video_id and api_key:
            details = get_video_details(video_id, api_key)
            if details:
                metadata = {'id': video_id, **details}

        # Mode 3: Search query
        if not video_id:
            if not api_key:
                print(json.dumps({'error': 'No API key found in config/credentials/.env.'}))
                sys.exit(1)
            found_video, error = search_video(args.input, api_key)
            if error:
                print(json.dumps({'error': error}))
                sys.exit(1)
            video_id = found_video['id']
            metadata = found_video

    # Fetch Transcript
    formatted_transcript, raw_text, error = get_transcript(video_id)
    if error:
        print(json.dumps({'error': error, 'video_id': video_id, 'metadata': metadata}))
        sys.exit(1)

    result = {
        'metadata': metadata,
        'transcript_formatted': formatted_transcript,
        'transcript_raw': raw_text
    }
    print(json.dumps(result))

if __name__ == '__main__':
    main()
