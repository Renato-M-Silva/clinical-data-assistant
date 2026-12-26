"""Helpers for the RAG retrieval notebook: markdown chunking and retrieval evaluation."""

import re


def split_markdown(text, source, max_words=120):
    """
    Split a markdown file into chunks of at most max_words words (roughly).
    Every chunk keeps its source file and the closest heading above it,
    so a retrieved chunk can always be cited.
    """
    chunks = []
    heading = ""
    buffer, buffer_words = [], 0

    def flush():
        """Close the current chunk, if there is one."""
        nonlocal buffer, buffer_words
        if buffer:
            body = "\n".join(buffer)
            chunks.append({"source": source, "heading": heading, "text": body,
                           "search_text": f"{heading}. {body}"})   # heading helps the search
        buffer, buffer_words = [], 0

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:                                  # a blank line ends a paragraph
            flush()
            continue
        if stripped.startswith("#"):                      # a heading starts a new section
            flush()
            heading = stripped.lstrip("#").strip()
            continue
        if re.match(r"^\|[\s\-|:]+\|$", stripped):        # markdown table separator row
            continue
        n_words = len(stripped.split())
        if buffer and buffer_words + n_words > max_words:
            flush()
        buffer.append(stripped)
        buffer_words += n_words
    flush()
    return chunks


def keyword_hit(chunk_indices, chunks, expected_keyword):
    """True if any of the given chunks contains the expected keyword (case-insensitive)."""
    keyword = expected_keyword.lower()
    return any(keyword in chunks[i]["text"].lower() for i in chunk_indices)