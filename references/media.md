# ATF images and ZIPs

Use a self-contained original or authorized raster image. Check that labels remain readable when scaled down. For a chart, preserve equivalent data or an explanation in the lesson. Supply descriptive alt text that communicates the image's instructional purpose.

| MIME | Manifest path |
|---|---|
| `image/jpeg` | `assets/<id>.jpg` |
| `image/png` | `assets/<id>.png` |
| `image/webp` | `assets/<id>.webp` |

Each manifest ID needs at least one image block. Repeated references may reuse an asset. Every entry must match the exact path and MIME. A JSON blueprint requires local file selection for all declared images. A tutorial ZIP contains root `tutorial.json` and exactly the declared flat asset entries. Do not put URLs, presigned grants, remote references or filesystem paths into ATF.

An original must contain 1–5,000,000 bytes. Use a single frame, at most 2,560 px on either axis, and genuine bytes for the declared type. Arcelo checks the image container, rejects animation and trailing data, decodes the raster and generates a cleaned WebP. The optimized output cap is 1,000,000 bytes. The local checker uses Pillow for preflight. Arcelo's server decoder and optimization remain the authority for actual media admission.

Use stored ZIPs from the provided `pack` command. Arcelo accepts stored and supported deflate entries with known sizes, validates CRC and compares local headers with the central directory. Total archive bytes, including headers, must fit 50,000,000. Expanded bytes must fit 100,000,000, with ≤101 entries and at most a 100× ratio per entry. ZIP64, descriptors, encrypted entries, special files, directory entries, extras, comments and trailing bytes are outside the import profile. Use ASCII lowercase filenames. Do not use a generic archive tool that inserts hidden files or directory entries.

For a smaller package, select only the relevant chapter and manifest items, renumber positions and validate again. For a text-only derivative, replace each image with a descriptive paragraph and use `assets: []` after confirming the tradeoff with the learner. Arcelo may also require account capacity and enabled media uploads. A ZIP contains readable content. Check it before sharing.
