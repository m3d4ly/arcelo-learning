# Arcelo Tutorial Format v1

Use one object with `format: "ATF"`, numeric `version: 1`, `tutorial`, and `assets`. Keep `assets: []` for text-only content.

| Scope | Contract |
|---|---|
| Tutorial | `title`, `language`, `difficulty`, `objectives` (1–20), `prerequisites` (0–20), `chapters` (1–30). Optional `description` up to 10,000 characters. |
| Language | Arcelo's restricted BCP 47 shape. Lowercase 2–3 letter primary tag, optional 2–8 alphanumeric subtags, at most 35 characters, and accepted by `Intl.getCanonicalLocales`. E.g. `en`, `en-US`, `fr`. |
| Difficulty | `beginner`, `intermediate`, or `advanced`. |
| Chapter | `id`, `position`, `title`, `lessons` (1–50). |
| Lesson | `id`, `position`, `title`, `blocks` (1–100). |
| Block | `id`, `position`, `type`, `payload`. Payload depends on type. |
| Asset | `id`, `path`, `mime`. See [media](media.md). |

Titles are nonblank and up to 120 characters. Objectives and prerequisites are nonblank strings up to 300 characters. Apply the shared raw JSON rules listed in [ARF](arf.md). Chapter, lesson, block and asset IDs are unique across the entire document. Quiz choice IDs are local to one quiz. IDs use the same lowercase pattern as ARF. Number each chapter, lesson and block array from 1 in order without gaps. The entire tutorial allows at most 200 lessons, 2,000 blocks, 100 image occurrences and 100 distinct manifest entries.

Plan lessons around observable outcomes. Place a worked example before independent practice. Contrast a plausible error with the correct reasoning in feedback. Keep assessment answers and solutions in their respective payload fields. These are authored materials. Arcelo tracks learner answers and progress separately.

For staged authoring, generate one chapter or lesson at a time as complete ATF with a valid wrapper and renumbered positions. Preserve requested stable IDs when merging into the final document, and validate the assembled file again. Arcelo's separate Prompt builder expects text-only ATF for its tutorial modes. An outline response for that workflow uses one summary block per lesson. Use the library import for a full tutorial or a media package.

In Arcelo open **Tutorials → Import tutorial**, select or paste the file, and preview. Confirm to create a private draft. Review instructional correctness, sources, assessment feedback, content rights and accessibility before marking the draft ready. ARF and ATF imports are independent. Connect a tutorial to a roadmap later in the app if needed.
