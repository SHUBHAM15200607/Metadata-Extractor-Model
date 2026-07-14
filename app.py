"""
File Metadata Extraction Tool
-----------------------------
Upload a file (image, PDF, Word doc, audio, or video) and this tool
extracts hidden metadata stored inside it - things like camera model,
GPS location, author name, creation date, software used, etc.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

import os
from flask import Flask, render_template, request

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from pypdf import PdfReader
import docx
import mutagen
from hachoir.parser import createParser
from hachoir.metadata import extractMetadata

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------------------------------------------------------------------
# Extractors for each file type
# ---------------------------------------------------------------------------

def get_decimal_from_dms(dms, ref):
    """Convert GPS coordinates from (degrees, minutes, seconds) to a single
    decimal number, which is the normal way locations are shown on maps."""
    degrees, minutes, seconds = dms
    decimal = float(degrees) + float(minutes) / 60 + float(seconds) / 3600
    if ref in ["S", "W"]:
        decimal = -decimal
    return round(decimal, 6)


def extract_image_metadata(path):
    data = {}
    try:
        image = Image.open(path)
        data["Format"] = image.format
        data["Image Size"] = f"{image.size[0]} x {image.size[1]} pixels"
        data["Color Mode"] = image.mode

        exif_data = image._getexif()
        if exif_data:
            gps_info = {}
            for tag_id, value in exif_data.items():
                tag = TAGS.get(tag_id, tag_id)
                if tag == "GPSInfo":
                    for gps_tag_id, gps_value in value.items():
                        gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                        gps_info[gps_tag] = gps_value
                else:
                    # Skip huge/binary fields that aren't useful to display
                    if tag not in ("MakerNote", "UserComment"):
                        data[str(tag)] = str(value)

            if "GPSLatitude" in gps_info and "GPSLongitude" in gps_info:
                lat = get_decimal_from_dms(
                    gps_info["GPSLatitude"], gps_info.get("GPSLatitudeRef", "N")
                )
                lon = get_decimal_from_dms(
                    gps_info["GPSLongitude"], gps_info.get("GPSLongitudeRef", "E")
                )
                data["GPS Location"] = f"{lat}, {lon} (view on Google Maps: https://maps.google.com/?q={lat},{lon})"
        else:
            data["Note"] = "No EXIF metadata found in this image."
    except Exception as e:
        data["Error"] = f"Could not read image metadata: {e}"
    return data


def extract_pdf_metadata(path):
    data = {}
    try:
        reader = PdfReader(path)
        info = reader.metadata
        if info:
            for key, value in info.items():
                clean_key = key.replace("/", "")
                data[clean_key] = str(value)
        data["Number of Pages"] = str(len(reader.pages))
        if not info:
            data["Note"] = "No metadata found in this PDF."
    except Exception as e:
        data["Error"] = f"Could not read PDF metadata: {e}"
    return data


def extract_docx_metadata(path):
    data = {}
    try:
        document = docx.Document(path)
        props = document.core_properties
        fields = {
            "Author": props.author,
            "Last Modified By": props.last_modified_by,
            "Title": props.title,
            "Subject": props.subject,
            "Created": props.created,
            "Last Modified": props.modified,
            "Revision Number": props.revision,
            "Comments": props.comments,
        }
        for key, value in fields.items():
            if value:
                data[key] = str(value)
        if not data:
            data["Note"] = "No metadata found in this document."
    except Exception as e:
        data["Error"] = f"Could not read document metadata: {e}"
    return data


def extract_audio_metadata(path):
    data = {}
    try:
        audio = mutagen.File(path, easy=True)
        if audio is None:
            data["Note"] = "Could not read audio metadata."
            return data
        if audio.info:
            data["Duration (seconds)"] = str(round(audio.info.length, 2))
            if hasattr(audio.info, "bitrate"):
                data["Bitrate"] = f"{audio.info.bitrate} bps"
        for key, value in audio.items():
            data[key] = ", ".join(value) if isinstance(value, list) else str(value)
        if not data:
            data["Note"] = "No metadata found in this audio file."
    except Exception as e:
        data["Error"] = f"Could not read audio metadata: {e}"
    return data


def extract_generic_metadata(path):
    """Fallback extractor for video files and anything else, using hachoir
    which supports a wide range of formats."""
    data = {}
    try:
        parser = createParser(path)
        if not parser:
            data["Note"] = "This file type isn't supported for metadata extraction."
            return data
        with parser:
            metadata = extractMetadata(parser)
        if metadata:
            for line in metadata.exportPlaintext():
                clean_line = line.lstrip("- ").strip()
                if ":" in clean_line:
                    key, value = clean_line.split(":", 1)
                    data[key.strip()] = value.strip()
        if not data:
            data["Note"] = "No metadata found in this file."
    except Exception as e:
        data["Error"] = f"Could not read file metadata: {e}"
    return data


def extract_metadata(path, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext in ("jpg", "jpeg", "png", "tiff", "bmp"):
        return "Image", extract_image_metadata(path)
    elif ext == "pdf":
        return "PDF Document", extract_pdf_metadata(path)
    elif ext == "docx":
        return "Word Document", extract_docx_metadata(path)
    elif ext in ("mp3", "flac", "wav", "ogg", "m4a"):
        return "Audio", extract_audio_metadata(path)
    else:
        return "Other / Video", extract_generic_metadata(path)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET", "POST"])
def index():
    results = None
    file_type = None
    filename = None

    if request.method == "POST":
        uploaded_file = request.files.get("file")
        if uploaded_file and uploaded_file.filename:
            filename = uploaded_file.filename
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            uploaded_file.save(save_path)

            file_type, results = extract_metadata(save_path, filename)

            # Clean up the uploaded file after reading its metadata
            try:
                os.remove(save_path)
            except OSError:
                pass

    return render_template(
        "index.html", results=results, file_type=file_type, filename=filename
    )


if __name__ == "__main__":
    app.run(debug=True)
