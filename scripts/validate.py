#!/usr/bin/env python3
"""Local ARF/ATF v1 preflight and creation of strict stored tutorial ZIPs."""
import argparse
from collections import Counter, deque
from decimal import Decimal
from functools import lru_cache
from io import BytesIO
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys
import unicodedata
import warnings
import zipfile
import zlib

from jsonschema import Draft202012Validator
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = 2_000_000
SOURCE = 5_000_000
ARCHIVE = 50_000_000
EXPANDED = 100_000_000
MAX_SIDE = 2560
EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
FORMATS = {"png": "PNG", "jpg": "JPEG", "webp": "WEBP"}
LOCAL_ID = re.compile(r"[a-z][a-z0-9_-]{0,63}")
ENTRY = re.compile(r"assets/[a-z][a-z0-9_-]{0,63}\.(png|jpg|webp)")
RESERVED = {"__proto__", "constructor", "prototype"}
JS_SPACE = "\u0009\u000a\u000b\u000c\u000d\u0020\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def bounded_read(path, cap):
    with Path(path).open("rb") as handle:
        data = handle.read(cap + 1)
    require(0 < len(data) <= cap, f"File must contain 1–{cap:,} bytes.")
    return data


def pairs(items):
    require(len(items) <= 7, "An object has more than seven keys.")
    result = {}
    for key, value in items:
        require(key not in RESERVED and key not in result, "Duplicate or reserved object key.")
        result[key] = value
    return result


def invalid_constant(_):
    raise Invalid("Nonfinite JSON number.")


def parse(raw):
    require(0 < len(raw) <= DOCUMENT, "JSON must fit 2,000,000 UTF-8 bytes.")
    # Bound container nesting before calling the standard parser. Ignore braces in strings.
    text = raw.decode("utf-8")
    depth = 0
    for token in re.finditer(r'"(?:[^"\\]|\\.)*"|[\[\]{}]', text, re.DOTALL):
        symbol = token.group()
        if symbol in ("[", "{"):
            depth += 1
            require(depth <= 24, "JSON nesting exceeds 24 containers.")
        elif symbol in ("]", "}"):
            depth -= 1
    doc = json.loads(text, object_pairs_hook=pairs, parse_float=Decimal,
                     parse_int=Decimal, parse_constant=invalid_constant)

    def normalize(value, field=""):
        if isinstance(value, dict):
            for key, child in value.items():
                normalize(key)
                value[key] = normalize(child, key)
        elif isinstance(value, list):
            require(len(value) <= 2000, "Array exceeds the v1 document limit.")
            return [normalize(child) for child in value]
        elif isinstance(value, str):
            require("\0" not in value and not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
                    "Invalid Unicode scalar or NUL.")
            require(bool(value.strip(JS_SPACE)), "Blank strings are outside the v1 contract.")
        elif isinstance(value, Decimal):
            result = float(value)
            require(math.isfinite(result), "Nonfinite JSON number.")
            if field in {"position", "version", "level"}:
                require(value == value.to_integral_value(), f"{field} must be exactly integral.")
            return int(result) if result.is_integer() else result
        return value

    return normalize(doc)


@lru_cache(maxsize=2)
def schema(format_name):
    name = format_name.lower() + "-v1.schema.json"
    return Draft202012Validator(json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8")))


def validate_id(value):
    require(LOCAL_ID.fullmatch(value) and value not in RESERVED, "Invalid local identifier.")


def utf16_size(text):
    return len(text.encode("utf-16-le")) // 2


def roadmap(graph):
    nodes = {}
    for node in graph["nodes"]:
        key = node["id"]
        validate_id(key)
        require(key not in nodes, "Duplicate roadmap node ID.")
        nodes[key] = set()
    for description in [graph, *graph["nodes"]]:
        require(utf16_size(description["title"].strip(JS_SPACE)) <= 120
                and utf16_size(description.get("description", "")) <= 10000,
                "ARF titles and descriptions exceed the UTF-16 length limit.")
    incoming = Counter()
    for edge in graph["edges"]:
        source, target = edge["source"], edge["target"]
        require(source in nodes and target in nodes, "Edge refers to an unknown node.")
        require(source != target and target not in nodes[source], "Self dependency or duplicate edge.")
        nodes[source].add(target)
        incoming[target] += 1
    ready = deque(n for n in nodes if not incoming[n])
    visited = 0
    while ready:
        visited += 1
        for child in nodes[ready.popleft()]:
            incoming[child] -= 1
            if not incoming[child]:
                ready.append(child)
    require(visited == len(nodes), "Roadmap contains a prerequisite cycle.")


def language_tag(tag):
    # Arcelo's locale check uses Intl. Pass input as an argument, never as JavaScript.
    try:
        result = subprocess.run(
            ["node", "-e", "try{if(Intl.getCanonicalLocales(process.argv[1]).length!==1)process.exit(1)}catch{process.exit(1)}", tag],
            timeout=5, capture_output=True, check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise Invalid("Node.js is required for the ATF locale check.") from exc
    require(result.returncode == 0, "Invalid ATF language tag.")


def diagram(payload):
    kind = payload["kind"]
    header = {"sequence": "sequenceDiagram", "er": "erDiagram", "state": "stateDiagram-v2"}.get(kind)
    lines = [line.strip(JS_SPACE) for line in re.split(r"\r?\n", payload["source"])]
    require(len(lines) <= 80, "Diagram exceeds 80 lines.")
    require(lines[0] == header if header else lines[0] in {"flowchart LR", "flowchart TD"},
            "Diagram header does not match its kind.")
    identifier = r"[A-Za-z][A-Za-z0-9_]{0,63}"
    box = rf"({identifier})(?:\[([^\[\]]{{1,120}})\])?"
    names = set()
    links = 0
    in_entity = False

    def label_ok(label):
        return (label is None or (0 < len(label) <= 120
                and unicodedata.category(label[0])[0] in "LN"
                and all(c in " ,_-" or unicodedata.category(c)[0] in "LN" for c in label)))

    for number, line in enumerate(lines[1:], 2):
        if not line:
            continue
        error = f"Unsupported diagram syntax on line {number}."
        label = left = right = None
        require(not re.match(r"(click|style|classDef|class|linkStyle|subgraph|end|direction|include|callback|config|href)\b", line, re.I), error)
        if in_entity:
            if line == "}":
                in_entity = False
            else:
                require(re.fullmatch(rf"{identifier} +{identifier}(?: (?:PK|FK|UK))?", line), error)
            continue
        if header is None:
            match = re.fullmatch(rf"{box}(?: *--> *{box})?", line)
            require(match and (match[2] or match[3]), error)
            left, label, right, other_label = match.groups()
            require(label_ok(other_label), error)
        elif kind == "sequence":
            match = re.fullmatch(rf"participant ({identifier})(?: as (.+))?", line)
            if match:
                left, label = match.groups()
            else:
                match = re.fullmatch(rf"({identifier}) *--?>> *({identifier}) *: *(.+)", line)
                require(match, error)
                left, right, label = match.groups()
        else:
            match = re.fullmatch(rf"({identifier})( +\{{)?", line)
            if match:
                left, brace = match.groups()
                require(not brace or kind == "er", error)
                in_entity = bool(brace)
            else:
                rule = (rf"({identifier}) *--> *({identifier})(?: *: *(.+))?" if kind == "state"
                        else rf"({identifier}) (?:\|\||\|o|\}}o|\}}\|)--(?:\|\||o\||o\{{|\|\{{) ({identifier}) *: *(.+)")
                match = re.fullmatch(rule, line)
                require(match, error)
                left, right, label = match.groups()
        require(label_ok(label), error)
        names.add(left)
        if right:
            names.add(right)
            links += 1
        require(len(names) <= 40 and links <= 60, "Diagram exceeds entity or connection limit.")
    require(names and not in_entity, "Incomplete diagram.")


def tutorial(doc):
    ids, used = set(), set()
    counts = Counter()

    def register(item, position=None):
        key = item["id"]
        validate_id(key)
        require(key not in ids, "Duplicate ATF document ID.")
        ids.add(key)
        if position is not None:
            require(item["position"] == position, "Positions must be consecutive and one-based.")

    meta = doc["tutorial"]
    language_tag(meta["language"])
    manifest = {}
    for asset in doc["assets"]:
        register(asset)
        expected = "assets/" + asset["id"] + "." + EXT[asset["mime"]]
        require(asset["path"] == expected, "Asset path must match its local ID and MIME.")
        manifest[asset["id"]] = asset
    for ci, chapter in enumerate(meta["chapters"], 1):
        register(chapter, ci)
        for li, lesson in enumerate(chapter["lessons"], 1):
            register(lesson, li)
            counts["lessons"] += 1
            heading = 1
            for bi, block in enumerate(lesson["blocks"], 1):
                register(block, bi)
                counts["blocks"] += 1
                kind, payload = block["type"], block["payload"]
                if kind == "heading":
                    require(payload["level"] <= heading + 1, "Skipped lesson heading level.")
                    heading = payload["level"]
                elif kind == "image":
                    counts["images"] += 1
                    used.add(payload["assetId"])
                elif kind == "table":
                    require(all(len(row) == len(payload["headers"]) for row in payload["rows"]),
                            "Table row width differs from headers.")
                elif kind == "quiz":
                    choice_ids, wording = set(), set()
                    for choice in payload["choices"]:
                        validate_id(choice["id"])
                        choice_ids.add(choice["id"])
                        wording.add(unicodedata.normalize("NFC", choice["text"].strip(JS_SPACE)).upper().lower())
                    require(len(choice_ids) == len(wording) == len(payload["choices"]), "Duplicate quiz choice.")
                    require(payload["answer"] in choice_ids, "Quiz answer must name a choice ID.")
                elif kind == "mermaid":
                    diagram(payload)
    for field, maximum in (("lessons", 200), ("blocks", 2000), ("images", 100)):
        require(counts[field] <= maximum, f"ATF exceeds the overall {field} limit.")
    require(used == set(manifest), "ATF has a missing or unused manifest item.")


def document(raw):
    doc = parse(raw)
    require(isinstance(doc, dict) and doc.get("format") in ("ARF", "ATF"), "Expected ARF or ATF.")
    issue = next(schema(doc["format"]).iter_errors(doc), None)
    if issue:
        path = "/" + "/".join(map(str, issue.absolute_path))
        raise Invalid(f"{path}: structure rejected by rule {issue.validator}.")
    if doc["format"] == "ARF":
        roadmap(doc["roadmap"])
    else:
        tutorial(doc)
    return doc


def image_preflight(data, extension):
    fmt = FORMATS[extension]
    require(0 < len(data) <= SOURCE, "Image must fit 5,000,000 bytes.")
    if extension == "png":
        require(data.startswith(b"\x89PNG\r\n\x1a\n"), "PNG signature mismatch.")
        cursor = 8
        while cursor + 12 <= len(data):
            size, tag = struct.unpack_from(">I4s", data, cursor)
            cursor += 12 + size
            require(cursor <= len(data) and tag != b"acTL", "Invalid or animated PNG.")
            if tag == b"IEND":
                require(size == 0 and cursor == len(data), "PNG has trailing data.")
                break
        else:
            raise Invalid("PNG has no complete end marker.")
    elif extension == "webp":
        require(len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
                and int.from_bytes(data[4:8], "little") + 8 == len(data), "Invalid WebP envelope.")
        cursor = 12
        frames = 0
        tags = {b"VP8 ", b"VP8L", b"VP8X", b"ALPH", b"ICCP", b"EXIF", b"XMP "}
        while cursor + 8 <= len(data):
            tag, size = struct.unpack_from("<4sI", data, cursor)
            require(tag in tags, "Unsupported WebP chunk.")
            frames += tag in {b"VP8 ", b"VP8L"}
            cursor += 8 + size + size % 2
        require(frames == 1 and cursor == len(data), "Invalid WebP frame or trailing data.")
    else:
        jpeg_end(data)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=[fmt]) as source:
                require(source.format == fmt and getattr(source, "n_frames", 1) == 1,
                        "MIME mismatch or animated image.")
                require(all(1 <= side <= MAX_SIDE for side in source.size),
                        "Image exceeds 2,560 × 2,560 pixels.")
                source.verify()
            with Image.open(BytesIO(data), formats=[fmt]) as source:
                source.load()
    except (OSError, SyntaxError, Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
        raise Invalid("Image failed decoder preflight.") from exc


def jpeg_end(data):
    require(data.startswith(b"\xff\xd8\xff"), "JPEG signature mismatch.")
    index, entropy = 2, False
    while index < len(data):
        if entropy:
            index = data.find(b"\xff", index)
        require(index >= 0 and data[index] == 0xFF, "Invalid JPEG marker.")
        while index < len(data) and data[index] == 0xFF:
            index += 1
        require(index < len(data), "Truncated JPEG marker.")
        marker = data[index]
        index += 1
        if marker == 0xD9:
            require(index == len(data), "JPEG has trailing data.")
            return
        if entropy and (marker == 0 or 0xD0 <= marker <= 0xD7):
            continue
        require(index + 2 <= len(data), "Truncated JPEG segment.")
        size = int.from_bytes(data[index:index + 2], "big")
        require(size >= 2 and index + size <= len(data), "Invalid JPEG segment length.")
        entropy = marker == 0xDA
        index += size
    raise Invalid("JPEG has no end marker.")


def archive_entries(raw):
    """Validate exact records before any decompression. Yield trusted record metadata."""
    require(22 <= len(raw) <= ARCHIVE, "ZIP outside allowed size.")
    end = len(raw) - 22
    magic, disk, cd_disk, disk_count, count, cd_size, cursor, comment = struct.unpack_from("<4s4H2IH", raw, end)
    require(magic == b"PK\x05\x06" and disk == cd_disk == comment == 0
            and 1 <= count == disk_count <= 101 and cursor + cd_size == end, "Unsupported ZIP directory.")
    start = cursor
    entries, ranges = {}, []
    expanded = 0
    for _ in range(count):
        require(cursor + 46 <= end, "Truncated ZIP directory entry.")
        (magic, _, version, flags, method, clock, date, crc, packed, size, nlen, extra,
         comment, disk, _, attributes, offset) = struct.unpack_from("<4s6H3I5H2I", raw, cursor)
        require(magic == b"PK\x01\x02" and version <= 20 and flags in (0, 2048) and method in (0, 8)
                and extra == comment == disk == 0 and not attributes & 24
                and attributes >> 28 in (0, 8), "Unsupported archive entry features.")
        require(nlen > 0 and nlen <= 90 and cursor + 46 + nlen <= end, "Invalid ZIP filename length.")
        name_bytes = raw[cursor + 46:cursor + 46 + nlen]
        name = name_bytes.decode("ascii")
        cursor += 46 + nlen
        require((name == "tutorial.json" or ENTRY.fullmatch(name)) and name not in entries, "Invalid or duplicate ZIP path.")
        require(0 < size <= (DOCUMENT if name == "tutorial.json" else SOURCE)
                and size <= packed * 100 and (method == 8 or size == packed), "ZIP entry exceeds size or expansion limit.")
        require(offset + 30 + nlen <= start, "Invalid ZIP local offset.")
        expected = (b"PK\x03\x04", version, flags, method, clock, date, crc, packed, size, nlen, 0)
        require(struct.unpack_from("<4s5H3I2H", raw, offset) == expected
                and raw[offset + 30:offset + 30 + nlen] == name_bytes, "ZIP header mismatch.")
        body = offset + 30 + nlen
        require(body + packed <= start, "ZIP data overlaps the directory.")
        entries[name] = (body, packed, method, size, crc)
        ranges.append((offset, body + packed))
        expanded += size
        require(expanded <= EXPANDED, "ZIP expanded total exceeds 100,000,000 bytes.")
    previous = 0
    for begin, finish in sorted(ranges):
        require(begin == previous, "ZIP entries overlap or contain extra data.")
        previous = finish
    require(previous == start and cursor == end and "tutorial.json" in entries, "Malformed ZIP section boundaries.")
    return entries


def read_entry(raw, entry):
    start, packed, method, size, crc = entry
    data = raw[start:start + packed]
    if method == 8:
        decoder = zlib.decompressobj(-15)
        data = decoder.decompress(data, size + 1)
        require(decoder.eof and not decoder.unused_data, "Invalid or oversized deflate stream.")
    require(len(data) == size and zlib.crc32(data) == crc, "ZIP entry length or CRC mismatch.")
    return data


def validate_zip(raw):
    entries = archive_entries(raw)
    doc = document(read_entry(raw, entries["tutorial.json"]))
    require(doc["format"] == "ATF", "tutorial.json must be ATF v1.")
    assets = doc["assets"]
    require(set(entries) == {"tutorial.json", *(a["path"] for a in assets)}, "ZIP files differ from the ATF manifest.")
    for asset in assets:
        image_preflight(read_entry(raw, entries[asset["path"]]), EXT[asset["mime"]])
    return doc


def pack(source_dir, output):
    source_dir, output = Path(source_dir), Path(output)
    raw = bounded_read(source_dir / "tutorial.json", DOCUMENT)
    doc = document(raw)
    require(doc["format"] == "ATF", "tutorial.json must be ATF v1.")
    files = [("tutorial.json", raw)]
    size = len(raw) + 22 + 76 + 2 * len("tutorial.json")
    for asset in doc["assets"]:
        path = source_dir / asset["path"]
        require(not path.is_symlink() and not path.parent.is_symlink(), "Select actual local image files.")
        data = bounded_read(path, SOURCE)
        size += len(data) + 76 + 2 * len(asset["path"])
        require(size <= ARCHIVE, "Stored ZIP exceeds 50,000,000 bytes including headers. Split the tutorial.")
        image_preflight(data, EXT[asset["mime"]])
        files.append((asset["path"], data))
    require(output.suffix == ".zip", "Use a lowercase .zip filename.")
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_STORED, allowZip64=False) as archive:
        for name, data in files:
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100644 << 16)
            archive.writestr(info, data)
    require(output.stat().st_size == size, "Written ZIP size differs from preflight.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="Validate ARF JSON, ATF JSON or ATF ZIP.")
    validate.add_argument("file", type=Path)
    package = commands.add_parser("pack", help="Package tutorial.json and declared assets as a stored ZIP.")
    package.add_argument("directory", type=Path)
    package.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "pack":
            pack(args.directory, args.output)
            print(f"Created {args.output.name}")
        elif args.file.suffix == ".zip":
            validate_zip(bounded_read(args.file, ARCHIVE))
            print("Valid ATF v1 ZIP")
        else:
            doc = document(bounded_read(args.file, DOCUMENT))
            print(f"Valid {doc['format']} v1 JSON")
            if doc.get("assets"):
                print("This is an ATF media blueprint. Validate its bound images in a ZIP before importing.")
    except (ValueError, OSError, ArithmeticError, struct.error, zlib.error, RecursionError) as exc:
        print(f"Invalid: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
