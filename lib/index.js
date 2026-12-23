/**
 * DSH bundle plugin for Better Vibe Coding.
 *
 * Publishes the packaged `better-vibe-coding` skill to the harness skill
 * registry, so installing the bundle is enough to make it discoverable.
 * The provider follows the shape of DSH's bundled skill providers: a
 * host-wide provider at the bundled-skill rank whose resource base is the
 * skill directory. No DSH package is imported at runtime.
 */
import { readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { sep } from "node:path";
import { fileURLToPath } from "node:url";

const PROVIDER = "bvc-maintenance-skill";
/** Rank of a package-provided skill root (BUNDLED_SKILL_RANK). */
const RANK = 600;
const SKILL_DIR = fileURLToPath(new URL("../.agents/skills/better-vibe-coding", import.meta.url));
const SKILL_FILE = fileURLToPath(new URL("../.agents/skills/better-vibe-coding/SKILL.md", import.meta.url));

/** Cordis plugin identity. */
export const name = "bvc-skills";
/** The skill registry this plugin contributes to. */
export const inject = ["skills"];

/**
 * Parse the two plain frontmatter fields BVC uses.
 * @param raw - full SKILL.md text.
 * @param file - path included in diagnostics.
 * @returns skill name, description, and body without frontmatter.
 */
function parseSkill(raw, file) {
  const match = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u.exec(raw);
  if (match === null) throw new Error(`${PROVIDER}: ${file} has no YAML frontmatter`);
  const fields = {};
  for (const key of ["name", "description"]) {
    const field = new RegExp(`^${key}:\\s*(.*)$`, "mu").exec(match[1]);
    if (field === null) throw new Error(`${PROVIDER}: ${file} has no ${key}`);
    let value = field[1].trim();
    if (value.length > 1 && ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'")))) {
      value = value.slice(1, -1);
    }
    if (value === "") throw new Error(`${PROVIDER}: ${file} has an empty ${key}`);
    fields[key] = value;
  }
  if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/u.test(fields.name)) {
    throw new Error(`${PROVIDER}: ${file} has an invalid skill name`);
  }
  return { ...fields, content: raw.slice(match[0].length).trim() };
}

/** Build the registry candidate for the packaged skill. */
function candidate(skillName, description) {
  return {
    name: skillName,
    description,
    invocation: {
      modelInvocable: true,
      userInvocable: true
    },
    provider: PROVIDER,
    source: "bundled",
    rank: RANK,
    resourceBase: {
      kind: "directory",
      path: SKILL_DIR.split(sep).join("/")
    },
    locator: SKILL_FILE
  };
}

const provider = {
  name: PROVIDER,
  async list() {
    const { name: skillName, description } = parseSkill(await readFile(SKILL_FILE, "utf8"), SKILL_FILE);
    return [candidate(skillName, description)];
  },
  async get(selected) {
    const { rank: _rank, locator, ...summary } = selected;
    const { content } = parseSkill(await readFile(locator, "utf8"), locator);
    return { ...summary, content };
  }
};

/** Register Better Vibe Coding as a host-wide skill provider. */
export function apply(ctx) {
  // Validate once at activation so a missing or malformed packaged skill fails
  // the plugin row instead of silently registering a provider that cannot list.
  parseSkill(readFileSync(SKILL_FILE, "utf8"), SKILL_FILE);
  ctx.skills.registerProvider(() => provider);
}
