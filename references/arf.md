# Arcelo Roadmap Format v1

Use one object with `format: "ARF"`, numeric `version: 1`, and `roadmap`. The roadmap has `title`, optional `description`, `nodes` and `edges`. Unknown fields fail validation.

| Item | Contract |
|---|---|
| Node | `id`, `title`, `kind`. Optional `description` and `position`. |
| Kind | `skill`, `topic`, `module`, `project`. |
| Prerequisite edge | `source` is the prerequisite node ID and `target` is the dependent node ID. |
| Local ID | 1–64 characters, starts with a lowercase ASCII letter, then lowercase letters, digits, underscores or hyphens. Reserve `constructor` and `prototype`. |
| Position | Exact `{ "x": number, "y": number }` shape, finite, each within ±100,000. |
| Limits | 500 nodes, 2,000 edges. Title up to 120 and description up to 10,000. ARF also applies UTF-16 limits after title trimming. |

Every node ID must be unique. Reject unknown endpoints, self-links, duplicate directed edges and cycles, including cycles in a disconnected component. Empty arrays are structurally valid. Author useful connected progressions for real learning goals. Default to omitting every position so the Arcelo preview can propose a layout. Review a partial layout before confirming because a proposed layout can replace supplied coordinates.

Use a small project as the endpoint and work backward from the evidence of competence. Add prerequisite edges for material dependencies. A topological order is one possible sequence, and independent branches can be learned in parallel.

In Arcelo open **Roadmaps → Import**, load the file or paste JSON, preview, and create a copy. Import assigns fresh application IDs. Keep history, links to app records, assessments, progress and account fields outside ARF.

Both formats require valid UTF-8, at most 2,000,000 bytes and at most 24 nested containers. Reject duplicate object keys after decoding escapes, reserved object keys `__proto__`, `prototype`, `constructor`, NUL, lone surrogates and nonfinite numbers. Numeric `1.0` denotes version 1. Do not encode numeric fields as strings. The runtime also checks the exact integrality of version, ATF position and heading level before any binary-number rounding.
