# "Document" with one meaning in what a person reads: the census and the ruling (issue 2818)

CXO, 2026-12-24. Census printed by a script over every string literal in `services/` and `web/` (Python, excluding tests, docstrings and logger calls) that holds `document`, `file`, `upload`, `artifact` or `saved output` and reads as a sentence, plus the templates read by grep. 676 candidate strings in 189 files; the reply-bearing ones are in the ten files below. **Not covered:** strings assembled from parts, the model's own replies (the floor and the classifier's prompts), and the templates beyond the ones grepped. The count is of candidates, not of sentences a person has been shown.

## What a person is told today, by surface

| Surface | The word it uses for the same thing |
|---|---|
| **Navigation** (`nav_rail.html`, the page title and heading of `/files`) | **Documents** (a PM-approved label, 2026-06-19: `/files` shown as "Documents") |
| **Page filter** (`files.html`) | `Generated artifacts` |
| **Page empty state** (`document_window.html`) | `No documents yet` / `Upload files or connect Notion` |
| **Chat: summarize, analyze, compare** (`documents.py`, `workflow_entries.py`, `rail_read_failure.py`) | `your files`, `uploaded files`, `your uploads`, `uploaded documents`, `that document`, `those files` in one reply family |
| **Chat: errors** (`document_handlers.py`) | `File not found in storage`, `No document found. Please upload a document first.`, `No key findings were extracted from this document.` |
| **API replies a person can meet** (`files.py`, `artifacts.py`) | `Failed to upload file`, `Choose a file first`, `That file is too large`, `Failed to save artifact`, `Artifact not found.` |
| **System errors** (`user_friendly_errors.py`) | `I can't find that file.` (about a path on disk: not a person's document) |

Two things stand out. **The page says Documents and its filter says artifacts; chat says files, uploads and documents.** And **`artifact` appears in sentences a person can read** (`Failed to save artifact`, `Artifact not found.`, `Generated artifacts`): it is the code's word, not a person's.

## The ruling

**One word: document.** For everything on the Documents page, uploaded or made by Piper.
- **document:** the noun, everywhere a person reads one: chat, page, errors.
- **upload / uploaded:** only for how it got there ("a document you uploaded"), never as the noun (`your uploads` goes).
- **file:** only for the act of choosing or sending one from the computer, a file type, a file name, and a path on disk (`Choose a file first`, `That file is too large`, `I can't find that file` for a path). Not as the noun for the thing Piper keeps.
- **artifact:** retired from anything a person reads. A thing Piper wrote and saved is a **saved document**: `Generated artifacts` becomes `Documents Piper wrote`, `Failed to save artifact` becomes `I couldn't save that document.`
- **saved output:** not used.
- A **Notion page** stays a Notion page, never a document.

Why document and not file: the page and the nav already say Documents (a label the PM approved), the data model is moving to one `documents` record per upload and saved output (2813), and "file" is the word for the thing on the person's computer, which Piper's copy of it is not.

## The lines that change (the build is Lead's; each is the sentence now, then the sentence after)

| Where | Now | After |
|---|---|---|
| `documents.py` | `I don't see that document among your uploads. Paste the text here and I'll work with it.` | `I don't see that document among the ones you've uploaded. Paste the text here and I'll work with it.` |
| `documents.py` | `You've uploaded a few files and I'm not sure which one you mean: …  Tell me the exact file name, or paste the text here.` | `You've uploaded a few documents and I'm not sure which one you mean: …  Tell me the exact name, or paste the text here.` |
| `documents.py` | `… in your files but couldn't read its content. It may have been removed. Try uploading it again.` | `… in your documents but couldn't read its content. It may have been removed. Try uploading it again.` |
| `documents.py` | `I couldn't tell which document you mean. Name an uploaded file or a Notion page, or paste the text here and I'll work with it.` | `I couldn't tell which document you mean. Name a document you've uploaded or a Notion page, or paste the text here and I'll work with it.` |
| `workflow_entries.py` | `I need two documents to compare. Name two uploaded files, or paste the text of both here.` | `I need two documents to compare. Name two you've uploaded, or paste the text of both here.` |
| `workflow_entries.py` | `I don't see any uploaded documents I can summarize. Upload the file on the Files page and ask me again …` | `I don't see any uploaded documents I can summarize. Upload one on the Documents page and ask me again …` (the page's name is Documents) |
| `workflow_entries.py` | `You've uploaded a few files and I'm not sure which one you mean — which should I summarize?` | `You've uploaded a few documents and I'm not sure which one you mean — which should I summarize?` |
| `workflow_entries.py` | `I found those files but couldn't read the content of one of them. …` and `I had trouble reading your files just now. …` | `I found those documents but …` and `I had trouble reading your documents just now. …` |
| `workflow_entries.py` | `… from your files.` and `… in your uploads. Paste the text here …` | `… from your documents.` and `… among your documents. Paste the text here …` |
| `rail_read_failure.py` | `your uploaded files` (two places) | `your uploaded documents` |
| `document_handlers.py` | `File not found in storage:` (four places) | `I couldn't find that document in storage.` (a person-facing line, no colon and raw name) |
| `document_handlers.py` | `No document found. Please upload a document first.` | `I don't see a document to read. Upload one on the Documents page and ask me again.` |
| `files.py` (API replies) | `Failed to upload file`, `Failed to delete file`, `Failed to list files`, `Failed to retrieve file`, `Failed to download file`, `Failed to preview file` | `I couldn't upload that document.`, `…delete that document.`, `…list your documents.`, `…open that document.`, `…download that document.`, `…preview that document.` (one tense and voice, as the rest of Piper speaks) |
| `files.py` | `File not found: …` | `I couldn't find that document.` (no raw id) |
| `files.py` | `This file is no longer available. Please upload it again.` / `Choose a file first.` | `This document is no longer available. Please upload it again.` / `Choose a file first.` (the act of choosing stays "file") |
| `artifacts.py` | `Failed to save artifact.`, `Artifact not found.`, `Failed to list artifacts.` and the three kin | `I couldn't save that document.`, `I couldn't find that document.`, `I couldn't list your documents.` and kin |
| `files.html` | filter `Generated artifacts` | `Documents Piper wrote` |

**Not changed:** `user_friendly_errors.py` (`I can't find that file.`): it is about a path on disk. The `/documents` page and the six `/api/v1/documents` routes: not words (2819). `Choose a file first` and `That file is too large`: the act of choosing, and a size limit on the thing from the computer.

**Left for a later read, not ruled here:** the model's own replies (the floor and the classifier produce `file` and `document` freely); a pin can only catch code-built lines. The strings assembled from parts and the template strings beyond the grep need Lead's own list at build time.

## Pin (acceptance row 3)

A test that fails when a code-built reply or API message uses `artifact` or `saved output` anywhere a person reads it, and uses `file`/`files`/`upload(s)` as the noun for a document (the retired forms above). It is a list of retired phrases checked against the string literals of the reply-bearing modules, as the census did, with the allowed exceptions named one by one (path on disk, choosing a file, size limit). Lead builds it; I review it with the changed lines.

## What I need next

- Lead: build the changed lines from the table, tell me any sentence whose context I have not seen (a line assembled from parts), and send the rendered lines for my read.
- Web, after serving: the summarize, compare and not-found replies quoted whole, the page filter, and one API failure if it can be provoked safely.
