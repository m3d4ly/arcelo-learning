// Optional parity suite. Run with Node 24 against a provisioned local Arcelo
// checkout. Exercise only its pure validation, preview and image processing.
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { readFile, readdir } from "node:fs/promises";
import { join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { test } from "node:test";

const repo = process.argv[2];
if (!repo) throw Error("Pass the absolute or relative path to a local Arcelo checkout.");
const root = fileURLToPath(new URL("..", import.meta.url));
const importFromArcelo = (path) => import(pathToFileURL(resolve(repo, path)).href);
const { validateDocument } = await importFromArcelo("src/features/formats/validate.js");
const { parseRoadmap, grid } = await importFromArcelo("src/features/portability/preview.js");
const { inspect } = await importFromArcelo("src/features/portability/tutorial.js");
const { directory, extract } = await importFromArcelo("src/features/portability/archive.js");
const { optimize } = await importFromArcelo("src/features/media/validate.js");
// The preview validator needs a temporary signing key. It stays in this process.
process.env.AUTH_SECRET = randomBytes(32).toString("hex");
const read = (path) => readFile(join(root, path));

test("all portable JSON examples and templates pass Arcelo format checks", async () => {
  for (const dir of ["assets/templates", "examples", "examples/reading-charts-media"]) {
    for (const file of await readdir(join(root, dir))) {
      if (!file.endsWith(".json")) continue;
      const raw = await read(join(dir, file));
      const result = validateDocument(raw);
      assert.ok(result.success, JSON.stringify(result.errors));
      if (result.data.format === "ARF") {
        const parsed = parseRoadmap(raw);
        assert.ok(parsed.success);
        const positioned = { ...parsed.data, roadmap: { ...parsed.data.roadmap, nodes: grid(parsed.data.roadmap) } };
        assert.ok(parseRoadmap(JSON.stringify(positioned)).success);
      }
    }
  }
});

test("text-only ATF passes the server import preview", async () => {
  const raw = await read("examples/read-bar-charts.atf.json");
  const result = inspect("fixture-owner", raw, []);
  assert.equal(result.document.tutorial.chapters[0].lessons.length, 2);
  assert.equal(result.jobs.length, 0);
});

test("strict media ZIP passes the actual package worker, preview and image processor", async () => {
  const packed = await read("examples/reading-charts.arcelo.zip");
  const files = directory(packed);
  const raw = await extract(packed, files.get("tutorial.json"));
  assert.deepEqual(Buffer.from(raw), await read("examples/reading-charts-media/tutorial.json"));
  let response;
  globalThis.self = { postMessage: (value) => { response = value; } };
  try {
    await importFromArcelo("src/features/portability/package.worker.js");
    await self.onmessage({ data: { file: new File([packed], "reading-charts.arcelo.zip"), images: [] } });
    assert.equal(response.error, undefined);
    assert.equal(response.descriptors.length, 1);
    const bundle = inspect("fixture-owner", Buffer.from(response.text), response.descriptors);
    assert.equal(bundle.jobs.length, 1);
    for (const entry of response.descriptors) {
      const path = "assets/" + entry.filename;
      const image = Buffer.from(await extract(packed, files.get(path)));
      const expected = await read(join("examples/reading-charts-media", path));
      assert.deepEqual(image, expected);
      const output = await optimize(image, {
        size_bytes: entry.size, checksum: entry.checksum, mime: entry.mime,
      });
      assert.equal(output.width, 960);
      assert.equal(output.height, 590);
      assert.ok(output.data.length <= 1_000_000);
    }
    const invalid = Buffer.concat([packed, Buffer.from([0])]);
    await self.onmessage({ data: { file: new File([invalid], "bad.zip"), images: [] } });
    assert.ok(response.error);
  } finally {
    delete globalThis.self;
  }
});

test("actual import validators reject representative graph, quiz and diagram errors", async () => {
  const arf = JSON.parse(await read("examples/read-bar-charts.arf.json"));
  arf.roadmap.edges.push({ source: "chart_audit", target: "axis_units" });
  assert.equal(parseRoadmap(JSON.stringify(arf)).success, false);
  const atf = JSON.parse(await read("examples/read-bar-charts.atf.json"));
  const lessons = atf.tutorial.chapters[0].lessons;
  const quiz = lessons[0].blocks.find((block) => block.type === "quiz");
  quiz.payload.answer = "unknown";
  assert.equal(validateDocument(JSON.stringify(atf)).success, false);
  quiz.payload.answer = "gap";
  const diagram = lessons[1].blocks.find((block) => block.type === "mermaid");
  diagram.payload.source += "\nstyle A fill red";
  assert.throws(() => inspect("fixture-owner", Buffer.from(JSON.stringify(atf)), []));
});
