# File Metadata Extraction Tool

A simple web app that extracts hidden metadata from uploaded files -
images, PDFs, Word documents, audio, and video.

## What is "metadata"?

Metadata is "data about data" - extra information stored inside a file
that isn't part of the visible content. For example, a photo file
doesn't just store the image - it can also store the camera model, the
exact date and time it was taken, and even the GPS location.

## Why this matters (cybersecurity relevance)

- **Privacy awareness**: people often unknowingly leak their location,
  device info, or identity when sharing photos or documents online.
- **OSINT (Open Source Intelligence)**: security researchers use
  metadata from public files to gather information during
  investigations.
- **Digital forensics**: metadata like creation/modification dates and
  author names is used as evidence in investigations.

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000, choose a file, and click
"Extract Metadata".

## Supported file types

| Type | Extensions | Library used | Example metadata shown |
|---|---|---|---|
| Images | .jpg, .jpeg, .png, .tiff, .bmp | Pillow | Camera model, GPS location, date taken |
| PDF | .pdf | pypdf | Author, title, creation software, page count |
| Word documents | .docx | python-docx | Author, last editor, created/modified dates |
| Audio | .mp3, .flac, .wav, .ogg, .m4a | mutagen | Artist, duration, bitrate, tags |
| Video / other | anything else | hachoir | Duration, format, creation date (varies by file) |

## How it works (high level)

1. User uploads a file through the web form.
2. The app looks at the file extension to figure out its type.
3. Based on the type, it calls the matching library to read the
   file's internal metadata structure.
4. Results are displayed in a table. The uploaded file is deleted from
   the server right after its metadata is read (not stored).

## Try it yourself

- Upload a photo taken on a phone with location services on - you may
  see its exact GPS coordinates.
- Upload a Word document you've edited before - you may see the
  original author's name even if you're not that person.
- Upload a PDF - you may see what software created it and when.

## Notes

- Uploaded files are processed temporarily and deleted right after
  metadata is extracted - nothing is stored permanently.
- Some files may have no metadata at all (it depends on the software
  that created them) - the tool will say so instead of erroring out.
