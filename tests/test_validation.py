"""Network-free portable validation tests."""
import copy
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate import Invalid, document, image_preflight, pack, validate_zip

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
ARF = json.loads((EXAMPLES / "read-bar-charts.arf.json").read_bytes())
ATF = json.loads((EXAMPLES / "read-bar-charts.atf.json").read_bytes())
MEDIA = EXAMPLES / "reading-charts-media"


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


class DocumentTests(unittest.TestCase):
    def test_valid_examples_and_templates(self):
        for path in [*EXAMPLES.glob("*.json"), *(ROOT / "assets/templates").glob("*.json"),
                     MEDIA / "tutorial.json"]:
            with self.subTest(path=path.name):
                self.assertIn(document(path.read_bytes())["format"], {"ARF", "ATF"})

    def test_strict_json_values(self):
        for body in (b'{"format":"ARF","f\\u006frmat":"ATF"}', b'{"__proto__":{}}',
                     b'{"x":"\\uD800"}', b'{"x":"\\u0000"}', b'{"x":Infinity}',
                     b'{"x":1e999}', b'{"version":1.00000000000000000001}', b"[" * 25 + b"]" * 25,
                     b" " * 2_000_001, b'{"x":"\xff"}'):
            with self.subTest(body=body[:60]):
                with self.assertRaises((Invalid, UnicodeError)):
                    document(body)
        self.assertEqual(document(encode(ARF).replace(b'"version": 1', b'"version": 1.00'))["version"], 1)

    def test_invalid_graphs(self):
        for bad_edge in (
            {"source":"chart_audit","target":"axis_units"}, {"source":"axis_units","target":"axis_units"},
            {"source":"axis_units","target":"missing"}, ARF["roadmap"]["edges"][0],
        ):
            with self.subTest(bad_edge=bad_edge):
                doc = copy.deepcopy(ARF)
                doc["roadmap"]["edges"].append(bad_edge)
                with self.assertRaises(Invalid):
                    document(encode(doc))

    def test_invalid_tutorials(self):
        changes = [
            lambda d, b: d["tutorial"].update(language="de-DE-DE"),
            lambda d, b: b[0].update(position=2),
            lambda d, b: b[0]["payload"].update(level=3),
            lambda d, b: b[1].update(id=b[0]["id"]),
            lambda d, b: b[3]["payload"]["rows"][0].pop(),
            lambda d, b: b[-1]["payload"].update(answer="unknown"),
            lambda d, b: b[-1]["payload"]["choices"][1].update(text="  3 BOOKS "),
            lambda d, b: d["assets"].append({"id":"x","path":"assets/x.png","mime":"image/png"}),
            lambda d, b: d["tutorial"].update(renderScript="text"),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                doc = copy.deepcopy(ATF)
                change(doc, doc["tutorial"]["chapters"][0]["lessons"][0]["blocks"])
                with self.assertRaises(Invalid):
                    document(encode(doc))

    def test_diagram_profiles(self):
        samples = {
            "flowchart": "flowchart TD\nA[Read] --> B[Check]",
            "system": "flowchart LR\nA[Input] --> B[Output]",
            "network": "flowchart LR\nA[Client] --> B[Service]",
            "sequence": "sequenceDiagram\nparticipant A as Reader\nA->>B: Get lesson",
            "state": "stateDiagram-v2\nDraft --> Ready: Review",
            "er": "erDiagram\nBOOK {\nint id PK\n}\nAUTHOR ||--o{ BOOK : writes",
        }
        for kind, source in samples.items():
            with self.subTest(kind=kind):
                doc = copy.deepcopy(ATF)
                block = doc["tutorial"]["chapters"][0]["lessons"][1]["blocks"][2]
                block["payload"].update(kind=kind, source=source)
                document(encode(doc))
                block["payload"]["source"] += "\nstyle A fill red"
                with self.assertRaises(Invalid):
                    document(encode(doc))


class PackageTests(unittest.TestCase):
    def test_pack_and_read(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "example.arcelo.zip"
            pack(MEDIA, output)
            self.assertEqual(validate_zip(output.read_bytes())["assets"][0]["id"], "books")
            with self.assertRaises(FileExistsError):
                pack(MEDIA, output)

    def test_declared_entry_deflate_and_crc(self):
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("tutorial.json", (MEDIA / "tutorial.json").read_bytes())
            archive.writestr("assets/books.webp", (MEDIA / "assets/books.webp").read_bytes())
        self.assertEqual(validate_zip(buffer.getvalue())["format"], "ATF")
        bad = bytearray((EXAMPLES / "reading-charts.arcelo.zip").read_bytes())
        bad[50] ^= 1
        for raw in (bytes(bad), buffer.getvalue() + b"x", buffer.getvalue()[:80]):
            with self.subTest(length=len(raw)):
                with self.assertRaises(Invalid):
                    validate_zip(raw)

    def test_package_manifest_and_paths(self):
        for path in ("assets/other.webp", "../books.webp"):
            with self.subTest(path=path):
                buffer = BytesIO()
                with zipfile.ZipFile(buffer, "w") as archive:
                    archive.writestr("tutorial.json", (MEDIA / "tutorial.json").read_bytes())
                    archive.writestr(path, (MEDIA / "assets/books.webp").read_bytes())
                with self.assertRaises(Invalid):
                    validate_zip(buffer.getvalue())

    def test_image_preflight(self):
        image = (MEDIA / "assets/books.webp").read_bytes()
        image_preflight(image, "webp")
        with self.assertRaises(Invalid):
            image_preflight(image + b"junk", "webp")
        with self.assertRaises(Invalid):
            image_preflight(image, "png")


if __name__ == "__main__":
    unittest.main()
