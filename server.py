#!/usr/bin/env python3
"""
moonpush.com MCP Server

An MCP server that lets AI agents upload and download files via moonpush.com.

Usage:
    python server.py                          # stdio transport (for Claude Desktop)
    python server.py --transport sse --port 8080  # SSE transport (for web clients)
"""

import sys
import os
import mimetypes
import urllib.request
import urllib.error
import json
import tempfile

from mcp.server.fastmcp import FastMCP

BASE_URL = os.environ.get("MOONPUSH_URL", "https://moonpush.com")

mcp = FastMCP(
    "moonpush",
    instructions=(
        "This server provides tools to upload and download files via moonpush.com. "
        "Use upload_file to share files with users by uploading them and returning a download link. "
        "Use download_file to retrieve files by their ID or full URL. "
        "Files auto-delete after 30 minutes. Max size: 1 GB. Any file type accepted. No auth required."
    ),
)


@mcp.tool()
def upload_file(file_path: str) -> str:
    """Upload a file to moonpush.com and get a shareable download link.

    Args:
        file_path: Absolute path to the file to upload.

    Returns:
        JSON string with upload details including the download URL.
    """
    file_path = os.path.expanduser(file_path)

    if not os.path.isfile(file_path):
        return json.dumps({"error": f"File not found: {file_path}"})

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return json.dumps({"error": "Cannot upload empty file."})
    if file_size > 1024 * 1024 * 1024:
        return json.dumps({"error": "File too large. Maximum size is 1 GB."})

    filename = os.path.basename(file_path)
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

    boundary = "----MCPUploadBoundary9876543210"

    with open(file_path, "rb") as f:
        file_data = f.read()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode() + file_data + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        f"{BASE_URL}/api/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode())
        return json.dumps(result, indent=2)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.readable() else str(e)
        return json.dumps({"error": f"Upload failed ({e.code}): {error_body}"})
    except Exception as e:
        return json.dumps({"error": f"Upload failed: {str(e)}"})


@mcp.tool()
def download_file(file_id: str, save_path: str = "") -> str:
    """Download a file from moonpush.com.

    Args:
        file_id: The file UUID or full download URL.
        save_path: Optional path to save the file. If empty, saves to a temp directory with the original filename.

    Returns:
        JSON string with the saved file path and metadata.
    """
    # Accept both full URL and just the ID
    if file_id.startswith("http"):
        url = file_id
        # Extract ID from URL
        file_id = file_id.rstrip("/").split("/")[-1]
    else:
        url = f"{BASE_URL}/api/dl/{file_id}"

    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=120) as resp:
            # Get original filename from Content-Disposition header
            cd = resp.headers.get("Content-Disposition", "")
            original_name = file_id
            if "filename=" in cd:
                parts = cd.split("filename=")
                if len(parts) > 1:
                    original_name = parts[1].split(";")[0].strip().strip('"').strip("'")
                    original_name = urllib.parse.unquote(original_name)

            content_type = resp.headers.get("Content-Type", "application/octet-stream")
            data = resp.read()

            if save_path:
                out_path = os.path.expanduser(save_path)
            else:
                tmp_dir = tempfile.mkdtemp(prefix="moonpush-")
                out_path = os.path.join(tmp_dir, original_name)

            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as f:
                f.write(data)

            return json.dumps({
                "saved_to": out_path,
                "original_name": original_name,
                "content_type": content_type,
                "size": len(data),
            }, indent=2)

    except urllib.error.HTTPError as e:
        if e.code == 404:
            return json.dumps({"error": "File not found. It may have been deleted or the ID is invalid."})
        elif e.code == 410:
            return json.dumps({"error": "File has expired. Files are auto-deleted after 30 minutes."})
        return json.dumps({"error": f"Download failed ({e.code})"})
    except Exception as e:
        return json.dumps({"error": f"Download failed: {str(e)}"})


@mcp.tool()
def upload_text(content: str, filename: str = "output.txt") -> str:
    """Upload text content as a file and get a shareable download link.

    Useful for sharing large text outputs, code, logs, or generated content.

    Args:
        content: The text content to upload.
        filename: The filename to use (default: output.txt). Use appropriate extension (.py, .json, .csv, etc.)

    Returns:
        JSON string with upload details including the download URL.
    """
    if not content.strip():
        return json.dumps({"error": "Cannot upload empty content."})

    content_type = mimetypes.guess_type(filename)[0] or "text/plain"
    file_data = content.encode("utf-8")
    boundary = "----MCPUploadBoundary9876543210"

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode() + file_data + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        f"{BASE_URL}/api/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode())
        return json.dumps(result, indent=2)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.readable() else str(e)
        return json.dumps({"error": f"Upload failed ({e.code}): {error_body}"})
    except Exception as e:
        return json.dumps({"error": f"Upload failed: {str(e)}"})


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
