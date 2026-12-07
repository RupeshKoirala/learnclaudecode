---
name: release-notes
description: Draft release notes from the change fragments in the changes/ folder. Use when the user asks for release notes, a changelog entry, or "what is in this release".
---

# Release notes

1. Get the pending changes. Prefer the `list_changes` tool from the `changes`
   MCP server. If it is not available, read every `.md` file in `changes/`.
2. Group the entries under these headings, in this order, and drop a heading
   that has no entries: **Breaking**, **Added**, **Fixed**, **Internal**.
3. Write one line per change, in the past tense, without the fragment's file
   name. Keep the author's wording where it is already clear.
4. If any entry is under **Breaking**, start the notes with a one-sentence
   warning that says what the reader has to do.
5. Show the draft and stop. Do not edit files, create a tag or push.
