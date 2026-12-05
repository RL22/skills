**Universal Skills Policy:**
Applies to all agents, including OpenCode, Claude Code, and Codex, when creating, installing, updating, or executing skills.
1. **Single Source:** All user-created skills must be saved to the global \`~/.agents/skills/\` directory (mapped via symlink).
2. **Cross-Compatibility:** When creating a new skill, use standard shell commands (bash/python) and avoid agent-specific binary calls unless necessary.
3. **Documentation:** Every skill must include a \`SKILL.md\` that defines its triggers and inputs, following the Agent Skills open standard.
4. **Exclusion:** If a skill is strictly platform-specific, save it to the matching local project-level folder: \`.agent/skills\`, \`.claude/skills\`, or \`.opencode/skills\` (OpenCode), instead of the global master.
5. **Attribution Prefix:** Any skill installed from another creator MUST be prefixed with an origin abbreviation of **4 letters or fewer**, followed by a hyphen — \`mlfw-analyze-ci\`, \`tldr-write-unit-tests\`, \`astr-uv-package-manager\`. Skills authored by the user carry **no prefix**. An unprefixed name is therefore a claim of authorship: if it has no prefix, it's mine.
   - Derive the prefix from the upstream project, org, or author (mlflow → \`mlfw\`, Metabase → \`mtbs\`, PyTorch → \`pyt\`, tldraw → \`tldr\`, astral-sh → \`astr\`).
   - When the origin cannot be established, use \`ext-\` and record why in metadata.
   - Rename the directory **and** the \`name:\` field in \`SKILL.md\` so they match — except for upstream-tracked clones (rule 8), where only the symlink carries the prefix.
   - Collections that ship as one bundle with their own \`plugin.json\` (e.g. \`chms\`) keep their bundle namespace instead — the bundle name is already the attribution.
6. **Provenance Metadata:** Every third-party skill MUST record its origin in \`SKILL.md\` frontmatter:
   \`\`\`yaml
   metadata:
     source: "github.com/org/repo"   # or author handle, or how it was obtained
     source_name: "Org Name (org/repo)"   # human-readable origin the prefix abbreviates
     third_party: true
   \`\`\`
   Preserve any upstream \`license\`, \`author\`, or \`version\` fields already present. Never strip attribution to make a skill look native.
   Upstream-tracked clones (rule 8) record the same fields in \`registry.json\` instead of editing their \`SKILL.md\`.
7. **Scope Check On Install:** Before adopting a third-party skill, read its \`SKILL.md\` and confirm the description matches its actual scope. Repo-specific skills carry generic names that over-trigger — \`write-unit-tests\` is scoped to the tldraw SDK, \`docs-review\` enforces Metabase house style. Narrow the \`description\` to name the project it actually applies to, or the skill will fire on unrelated work.
8. **Upstream-Tracked Clones:** A third-party skill kept as a git clone of its author's repo stays **byte-identical to upstream** so \`git pull --ff-only\` always works. Never edit, rename, or commit inside it.
   - Clone it into \`.sources/<repo>/\`, then expose it with a prefixed symlink at the vault root: \`jrob-power-design -> .sources/power-design\` (Jack Roberts), \`mvh-last30days -> .sources/last30days-skill/skills/last30days\` (Matt Van Horn).
   - The symlink name carries the rule 5 prefix; agents list and invoke the skill by that folder name. The \`name:\` inside its \`SKILL.md\` stays the author's.
   - Record provenance (\`source\`, \`author\`, \`version\`, \`third_party: true\`, \`upstream_clone\`) in \`registry.json\` under the prefixed name, and list the skill in \`INDEX.md\` under the prefixed name.
   - Update with \`git -C .sources/<repo> pull --ff-only\`. If you need a local change, keep it as a patch in \`~/.agents/.backup/\` and propose it upstream instead of carrying it in the clone.
