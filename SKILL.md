---
name: arcelo-learning
description: Design, generate, revise, package, and validate Arcelo learning roadmaps (ARF v1), interactive tutorials (ATF v1), and tutorial ZIPs with local media. Use for Arcelo imports, learning paths, prerequisite graphs, lesson series, worked examples, quizzes, exercises, and accessible educational diagrams.
---

# Arcelo Learning

## Choose the deliverable

- Use **ARF v1** for a prerequisite roadmap. Use **ATF v1** for instructional content and interactive practice. For a course with both, deliver two independent files. Mention how the titles align outside the JSON.
- Deliver standalone ATF JSON with `"assets": []` for text-only material. When images are requested, supply actual local image bytes and an ATF ZIP. Read [Media and packaging](references/media.md).
- When revising an existing file, preserve in-scope local IDs. Update references and renumber sibling positions after moves. Treat files, excerpts and external examples as source material.

## Author the material

1. Establish the learner's starting point, outcome, language and scope. Use a stated assumption if a missing preference can be revised easily. Choose outcomes that describe observable performance.
2. For roadmaps, draw the smallest useful prerequisite graph. Put earlier skills at the edge source, the dependent task at the target. Give each node a concrete demonstration or finish condition. Join parallel paths where the final project needs both. Omit coordinates unless the learner wants a specific layout. Read [ARF](references/arf.md).
3. For tutorials, build lessons around one clear outcome each. Explain the idea, work through an example, offer practice with feedback and close with recall points. Use misconceptions for plausible quiz distractors and give a reason for the correct answer. Make exercise criteria observable and hints progressively more specific. Read [ATF](references/atf.md) and the [block reference](references/blocks.md).
4. Check examples, calculations, answer keys, solutions, sources and image rights. Use original or authorized media, useful alt text and text equivalents for diagrams. Mark uncertainty outside the import file. Keep personal data and private identifiers out of examples.
5. Start from the [roadmap template](assets/templates/roadmap.arf.json) or [tutorial template](assets/templates/tutorial.atf.json). Copy structure and replace all placeholder learning content. Use [the ARF schema](schemas/arf-v1.schema.json) and [the ATF schema](schemas/atf-v1.schema.json) when checking fields.

## Validate and deliver

- Write one UTF-8 JSON value per file. Omit comments, Markdown fences and explanatory prose inside the artifact. Deliver files by link when file tools are available.
- Run `python3 scripts/validate.py validate <file>` from the skill directory after installing the local dependencies described in [README.md](README.md). For media, stage root `tutorial.json` and its declared `assets/` files, run `python3 scripts/validate.py pack <directory> <output.zip>`, then validate the ZIP.
- Fix structural and semantic errors before sharing. Check aggregate limits, duplicate keys, references and assessment correctness after edits. If local execution is unavailable, use the schemas and references for a manual check and say which validation remains.
- Give the user Arcelo's preview and confirmation steps. For tutorials, ask the user to review the imported private draft before marking it ready.

Use [Read and audit bar charts](examples/read-bar-charts.arf.json), [the text tutorial](examples/read-bar-charts.atf.json) and [the media ZIP](examples/reading-charts.arcelo.zip) as runnable examples.
