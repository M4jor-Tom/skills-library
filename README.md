# Skills library

`catalog.json` maps portable skill names to **complete directories**. `local`
points into this repository; `repo`, `rev`, `hash` and `path` identify a GitHub
archive and a directory below its stripped root. `collection` describes origin,
not membership. `requires` lists host capabilities, sibling skills, plugin assets
and tools needed for full functionality. It is not an installer. A profile must
select and provision compatible skills explicitly.

## Provenance

`inventory.json` is an audit trail, not a deployment list. Each `candidate` is a
colon-separated path from a configuration at a full commit, via an optional
package pin, to the actual skill directory. The pstack input starts directly at
`cursor/plugins`. Each row maps to one ID or explains an exclusion.

- Pi power `612e9e5` and game `75664ad`: tracked skills, package skill roots,
  explicit filters, the separate game router and declared npm skill directories.
- Claude power `6676c78` and game `e8b1a99`: tracked directories and exposed
  links only, resolving plugin roots at their gitlinks. GitHub and Playwright
  are MCP-only. The tracked bootstrap template is not a gitlink.
- Cursor plugins `af458a9`: `pstack/skills` only. Neither plugin agents nor
  example projects are standalone skills.

For shared upstream names the Pi pin wins, including ontology, Ponytail,
Superpowers, the official plugins, UI/UX and gamedev. Keep the alternative
Claude pins in the inventory even for identical trees. Graphify, llm-council,
MarkItDown and Playwright CLI had identical Git trees across all four inputs;
the local copies and Context7 come from Pi power. Game-from-ontology comes from
Claude game and bootstrap from Claude power. Preserve scripts, executable bits,
templates and references as data; do not activate bundled examples or hooks.

## Integration limits

- Do not deploy the `npm` collection alongside the packages that expose it.
  `pi-subagents@0.90.0` bundles `pi-subagents` and `council-mode`;
  `pi-ultra-compact@1.3.0` bundles `ultra-compact`. Catalog pins use their
  registry `gitHead` values (the last package ships CRLF rather than LF).
- Claude host and plugin requirements are not provided by a skill import.
  Understand Anything needs a built plugin; bootstrap needs Claude Code.
  Native Superpowers and Ponytail integrations must read managed skill paths.
- Keep referenced siblings together. Resolve the game router's category paths
  and the ontology workflow's `skills/` paths by deployed name. For pstack,
  map model rules and delegation to the host. Agents, the external help guide,
  Cursor cloud, transcript access and third-party plugins are not installed.
  Do not let helpers install dependencies into shared skill directories.

## Review an update

1. Enumerate the fixed Git trees and package manifests again. For npm compare
   the integrity-verified release tarball, including mode bits, to its gitHead.
   Update the independent input roots in `tests/test_catalog.py`, account for
   every candidate and resolve collisions by reviewing whole trees, not names.
2. Review runtime requirements and licenses. Check for escaping or cyclic links.
   Skills Manager skips symlinks; reject them or materialize reviewed in-tree
   targets as attributed local files. Never import personal or learned data.
3. For an external source, use the full commit and the unpacked SHA-256 SRI:

   ```sh
   url="https://github.com/$repo/archive/$rev.tar.gz"
   nix store prefetch-file --json --unpack "$url" | jq -r .hash
   ```

4. For a reviewed local tree update its integrity fixture with
   `nix hash path skills/NAME`. Run the checks below. Coordinate a change to
   any shared ID with all consumers before updating their pins.

## Checks

Use Python 3.11+, Nix with `nix-command`, Node 24 and network access to the
pinned archives. Tests inspect files without executing imported code.

```sh
python3 -m pip install check-jsonschema jsonschema PyYAML
python3 -m unittest discover -s tests
check-jsonschema --schemafile catalog.schema.json catalog.json
npx --yes markdownlint-cli2@0.25.0 README.md
```

Only this README is maintained prose. Skill Markdown is snapshot data.

## Licensing

A catalog entry grants no redistribution rights. Check the original terms,
asset licenses and required notices before copying, modifying or publishing.
The tracked profile skills retain their original terms. Graphify (Safi Shamsi,
MIT), Playwright CLI (Microsoft, Apache-2.0) and bootstrap (Quentin Lemaire,
MIT) include license texts beside the snapshots. Do not infer a blanket license
for locally authored material or third-party archives.
