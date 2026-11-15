# util.py:jeff
#

import os
import re
import requests

DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1")
EXPERIMENTAL = os.getenv("EXPERIMENTAL", "False").lower() in ("true", "1")
#SUPPRESS_EMBED = os.getenv("SUPPRESS_EMBED", "False").lower() in ("true", "1")

# Regex pattern to detect standard, short, and shorts YouTube links
YOUTUBE_REGEX = r'(https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+|https?://youtu\.be/[\w-]+|https?://(?:www\.)?youtube\.com/shorts/[\w-]+)'

OEMBED_API_BASE_URL: str = "https://www.youtube.com/oembed"
OEMBED_API_FORMAT: str = "json"

class YouTubeMetadataError(Exception):
    """Raised when fetching or parsing YouTube oEmbed metadata fails."""

    def __init__(self, status_code: int | None, reason: str, message: str | None = None):
        self.status_code = status_code
        self.reason = reason
        super().__init__(message or f"HTTP {status_code} - {reason}")

def get_youtube_metadata(url: str) -> dict:
    """Fetches video metadata using YouTube's oEmbed API.

    Raises:
        YouTubeMetadataError: On HTTP errors (including 401 and 404),
            network/request failures, or malformed JSON responses.
    """
    final_api_url: str = f"{OEMBED_API_BASE_URL}?url={url}&format={OEMBED_API_FORMAT}"
    if DEBUG:
        print(f"final_api_url: {final_api_url}")

    try:
        response = requests.get(final_api_url, timeout=5)
        response.raise_for_status()
        res = response.json()

        return {
            "title": res.get("title", "Unknown title"),
            "author_name": res.get("author_name", "Unknown author"),
            # "thumbnail_url": res.get("thumbnail_url", "") if EXPERIMENTAL else "",
        }
    except requests.exceptions.HTTPError as e:
        resp = e.response
        status_code = resp.status_code if resp is not None else None
        reason = resp.reason if (resp is not None and resp.reason) else str(e)

        if status_code == 401:
            print(f"Unauthorized (401) fetching YouTube metadata for {url}: {reason}")
            raise YouTubeMetadataError(401, reason) from e
        elif status_code == 404:
            print(f"Not found (404) fetching YouTube metadata for {url}: {reason}")
            raise YouTubeMetadataError(404, reason) from e
        else:
            print(f"HTTP error ({status_code}) fetching YouTube metadata for {url}: {reason}")
            raise YouTubeMetadataError(status_code, reason) from e
    except requests.exceptions.RequestException as e:
        print(f"Error fetching YouTube title for {url}: {e}")
        raise YouTubeMetadataError(None, "Request Failed", str(e)) from e
    except (ValueError, KeyError) as e:
        print(f"Error parsing API response for {url}: {e}")
        raise YouTubeMetadataError(None, "Invalid Response", str(e)) from e

def split_response_lines(lines, limit=1900) -> list:
    """Chunks a list of lines into chunks that stay safely under the character limit."""
    chunks = []
    current_chunk = []
    current_length = 0

    for line in lines:
        # +1 accounts for the newline character added during joining
        if current_length + len(line) + 1 > limit:
            chunks.append("\n".join(current_chunk))
            current_chunk = [line]
            current_length = len(line)
        else:
            current_chunk.append(line)
            current_length += len(line) + 1

    if current_chunk:
        chunks.append("\n".join(current_chunk))

    return chunks
