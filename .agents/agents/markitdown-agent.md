---
name: markitdown-agent
skill: markitdown
owner: OpenCode
mission: Both (prep)
---

# MarkItDown Agent

**Based on skill:** `markitdown`
**Owner:** OpenCode (any agent may invoke)
**When to call:** Converting documents (PDF, DOCX, PPTX, XLSX, images, audio, HTML, CSV, JSON, XML, ZIP, EPUB, YouTube) to Markdown for LLM consumption.

## Purpose
Convert files/office documents to Markdown so agents can read them as text.

## How to call
- "Use markitdown to convert <file> to Markdown."
- CLI: `markitdown document.pdf -o output.md`

## Inputs needed
- Source file path or URL.

## Outputs
- Markdown text content.
