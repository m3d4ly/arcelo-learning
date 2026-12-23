# Supported ATF blocks

Every block has one exact `payload` for its `type`. Use closed objects and nonblank text. Fields shown as optional can be omitted.

| Type | Payload and validation |
|---|---|
| `heading` | `level` 2, 3 or 4 and `text` ≤120. Start at level 2 in each lesson. Never jump down more than one heading level at a time. |
| `paragraph` | `text` ≤10,000. Content is plain text. |
| `list` | `ordered` boolean and `items` with 1–30 strings of ≤500. |
| `code` | `language` text/javascript/python/sql/json/html/css/bash and `source` ≤20,000. Examples are displayed as inert source. |
| `table` | `headers` with 1–10 strings, `rows` with 1–50 arrays. Every row matches header width. Cell text ≤300. |
| `callout` | `tone` note/tip/warning and `text` ≤2,000. |
| `image` | `assetId`, `alt` ≤300, optional `caption` ≤500 and `description` ≤2,000. |
| `mermaid` | `kind` flowchart/sequence/er/state/system/network, `source` ≤4,000, `description` ≤1,000. Arcelo currently presents an explanation and source disclosure. |
| `quiz` | `question` ≤1,000, `choices` with 2–6 `{id,text}` objects (text ≤500), `answer` matching a choice ID, `explanation` ≤2,000. Choice IDs and trimmed Unicode-normalized case-insensitive wording both must be unique per quiz. |
| `exercise` | `prompt` ≤2,000, `hints` with 0–5 strings of ≤500, `solution` ≤4,000, `criteria` with 1–8 strings of ≤300. |
| `summary` | `points` with 1–30 strings of ≤500. |

Use table cells for comparable values, plain paragraphs for explanations, and a quiz only when there is one defensible best answer. Follow a correct or incorrect answer with useful reasoning. Give progressively stronger exercise hints and a worked solution that satisfies each criterion. Interactive practice uses native Arcelo quiz and exercise blocks. Reserved block types such as flashcards, cloze, galleries and execution playgrounds are outside ATF v1.

## Restricted diagram forms

Keep to a single declaration or connection per line and prefer short labels. Use ASCII identifiers of 1–64 characters starting with a letter. Labels start with a Unicode letter or number and continue with letters, numbers, spaces, commas, underscores or hyphens, up to 120 characters. Limit the diagram to 80 lines, 40 distinct identifiers and 60 connections.

| Kind | First line | Allowed examples |
|---|---|---|
| flowchart, system, network | `flowchart LR` or `flowchart TD` | `A[Read counts] --> B[Compare values]` or `A[Read counts]` |
| sequence | `sequenceDiagram` | `participant A as Reader`, `A->>B: Review result`, `B-->>A: Show answer` |
| er | `erDiagram` | `BOOK {` then fields such as `int id PK`, then `}`. A relation uses solid cardinality, e.g. `AUTHOR ||--o{ BOOK : writes`. |
| state | `stateDiagram-v2` | `Draft --> Ready: Reviewed` or a bare name such as `Draft`. |

Include at least one entity. Use simple labels and plain arrows. Directives, links, styling, comments, HTML, class definitions, includes, callbacks and nested groups fail validation. Include equivalent prose for the diagram's main relationships.
