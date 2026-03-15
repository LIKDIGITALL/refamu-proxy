"""
Docs API — Serve documentation markdown files
==============================================
Provides endpoints to serve the documentation.
"""

import os
import re
from flask import Blueprint, jsonify, send_from_directory, request
from datetime import datetime

docs_bp = Blueprint("docs_api", __name__, url_prefix="/api/v2/docs")

# Path to docs directory
DOCS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")


def _parse_markdown_headings(content):
    """Extract headings from markdown content."""
    headings = []
    for line in content.split("\n"):
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            text = line.lstrip("#").strip()
            anchor = text.lower().replace(" ", "-")
            # Remove special characters
            anchor = re.sub(r"[^a-z0-9\-]", "", anchor)
            headings.append({"level": level, "text": text, "anchor": anchor})
    return headings


def _get_doc_structure():
    """Get the documentation structure from files."""
    structure = []

    # Main index
    index_file = os.path.join(DOCS_DIR, "index.md")
    if os.path.exists(index_file):
        with open(index_file, "r") as f:
            content = f.read()
            structure.append({
                "slug": "index",
                "title": "Accueil",
                "headings": _parse_markdown_headings(content),
            })

    # Get all md files
    for root, dirs, files in os.walk(DOCS_DIR):
        for file in sorted(files):
            if file.endswith(".md") and file != "index.md":
                rel_path = os.path.relpath(os.path.join(root, file), DOCS_DIR)
                slug = rel_path.replace(".md", "").replace("\\", "/")

                with open(os.path.join(root, file), "r") as f:
                    content = f.read()
                    # Get title from first heading
                    title = slug.split("/")[-1].replace("-", " ").title()
                    for line in content.split("\n"):
                        if line.startswith("# "):
                            title = line[2:].strip()
                            break

                    structure.append({
                        "slug": slug,
                        "title": title,
                        "headings": _parse_markdown_headings(content),
                    })

    return structure


@docs_bp.route("/")
def docs_index():
    """Get documentation structure."""
    structure = _get_doc_structure()
    return jsonify({
        "success": True,
        "data": structure,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    })


@docs_bp.route("/<path:slug>")
def get_doc(slug):
    """Get a specific documentation page."""
    # Handle index
    if slug == "index" or slug == "":
        slug = "index"
    else:
        slug = slug

    doc_path = os.path.join(DOCS_DIR, f"{slug}.md")

    if not os.path.exists(doc_path):
        # Try with index.md
        doc_path = os.path.join(DOCS_DIR, slug, "index.md")
        if not os.path.exists(doc_path):
            return jsonify({
                "success": False,
                "error": "Documentation non trouvée",
                "code": 404,
            }), 404

    with open(doc_path, "r") as f:
        content = f.read()

    # Get title from first heading
    title = slug.split("/")[-1].title() if "/" in slug else "Documentation"
    for line in content.split("\n"):
        if line.startswith("# "):
            title = line[2:].strip()
            break

    return jsonify({
        "success": True,
        "data": {
            "slug": slug,
            "title": title,
            "content": content,
            "headings": _parse_markdown_headings(content),
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
    })


@docs_bp.route("/search")
def docs_search():
    """Search documentation by keyword."""
    query = request.args.get("q", "").lower()
    if not query or len(query) < 2:
        return jsonify({
            "success": False,
            "error": "Query too short",
            "code": 400,
        }), 400

    results = []

    # Search in all md files
    for root, dirs, files in os.walk(DOCS_DIR):
        for file in files:
            if file.endswith(".md"):
                file_path = os.path.join(root, file)
                with open(file_path, "r") as f:
                    content = f.read().lower()
                    if query in content:
                        rel_path = os.path.relpath(file_path, DOCS_DIR)
                        slug = rel_path.replace(".md", "").replace("\\", "/")

                        # Get title
                        title = slug.split("/")[-1].title()
                        for line in open(file_path).read().split("\n"):
                            if line.startswith("# "):
                                title = line[2:].strip()
                                break

                        # Get snippet
                        lines = content.split("\n")
                        for i, line in enumerate(lines):
                            if query in line:
                                snippet = lines[max(0, i-1):i+2]
                                break
                        else:
                            snippet = lines[:3]

                        results.append({
                            "slug": slug,
                            "title": title,
                            "snippet": "\n".join([l.strip() for l in snippet if l.strip()])[:200],
                        })

    return jsonify({
        "success": True,
        "data": results,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    })
