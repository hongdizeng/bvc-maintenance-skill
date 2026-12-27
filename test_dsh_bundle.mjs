import assert from "node:assert/strict";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import { apply, inject, name } from "./lib/index.js";

const root = dirname(fileURLToPath(import.meta.url));

test("manifest declares a DSH bundle with the published entry points", () => {
  const manifest = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));
  assert.equal(manifest.name, "bvc-maintenance-skill");
  assert.equal(manifest.type, "module");
  assert.equal(manifest.dsh.bundle.patch, "./cordis.patch.yml");
  assert.equal(manifest.engines.dsh, "^0.3.0-rc.4 || ^0.4.0-rc.1");
  assert.ok(existsSync(join(root, manifest.dsh.bundle.patch)));
  assert.ok(existsSync(join(root, manifest.exports["."])));
  assert.equal(manifest.files.length > 0, true);
});

test("plugin registers one skill provider with DSH's skill service", () => {
  const factories = [];
  const ctx = {
    skills: {
      registerProvider(factory) {
        factories.push(factory({ signal: new AbortController().signal, invalidate() {} }));
      }
    }
  };
  apply(ctx);
  assert.equal(name, "bvc-skills");
  assert.deepEqual(inject, ["skills"]);
  assert.equal(factories.length, 1);
  assert.equal(factories[0].name, "bvc-maintenance-skill");
});

test("provider lists and loads the packaged BVC skill with its resources", async () => {
  const factories = [];
  apply({
    skills: {
      registerProvider(factory) {
        factories.push(factory({ signal: new AbortController().signal, invalidate() {} }));
      }
    }
  });
  const provider = factories[0];
  const listed = await provider.list({});
  assert.equal(listed.length, 1);
  const [selected] = listed;
  assert.equal(selected.name, "better-vibe-coding");
  assert.equal(selected.provider, "bvc-maintenance-skill");
  assert.equal(selected.source, "bundled");
  assert.equal(selected.rank, 600);
  assert.equal(selected.invocation.modelInvocable, true);
  assert.equal(selected.invocation.userInvocable, true);
  assert.ok(selected.description.startsWith("跨模型或会话交接任务"));
  assert.equal(selected.resourceBase.kind, "directory");
  const skillDir = join(root, ".agents", "skills", "better-vibe-coding");
  assert.equal(selected.resourceBase.path, skillDir.replaceAll("\\", "/"));
  assert.ok(existsSync(join(skillDir, "references", "core.md")));
  assert.ok(existsSync(join(skillDir, "scripts", "bvc.py")));

  const definition = await provider.get(selected, {});
  assert.equal(definition.name, selected.name);
  assert.equal(definition.description, selected.description);
  assert.equal(definition.resourceBase.path, selected.resourceBase.path);
  assert.ok(definition.content.startsWith("# Better Vibe Coding"));
  assert.ok(definition.content.includes("references/core.md"));
  assert.ok(!definition.content.startsWith("---"));
  assert.equal("locator" in definition, false);
  assert.equal("rank" in definition, false);
});

test("activation rejects a package whose packaged skill is missing or malformed", async () => {
  const temp = mkdtempSync(join(tmpdir(), "bvc-bundle-test-"));
  const ctx = {
    skills: {
      registerProvider() {
        throw new Error("a broken package must not register a provider");
      }
    }
  };
  try {
    mkdirSync(join(temp, "lib"));
    copyFileSync(join(root, "lib", "index.js"), join(temp, "lib", "index.js"));
    const missing = await import(`${pathToFileURL(join(temp, "lib", "index.js")).href}?missing`);
    assert.throws(() => missing.apply(ctx), { code: "ENOENT" });

    const skillDir = join(temp, ".agents", "skills", "better-vibe-coding");
    mkdirSync(skillDir, { recursive: true });
    const skillFile = join(skillDir, "SKILL.md");
    writeFileSync(skillFile, "---\nname: better-vibe-coding\n---\n# Missing description\n", "utf8");
    const incomplete = await import(`${pathToFileURL(join(temp, "lib", "index.js")).href}?incomplete`);
    assert.throws(() => incomplete.apply(ctx), /has no description/);

    writeFileSync(skillFile, "# No frontmatter\n", "utf8");
    const malformed = await import(`${pathToFileURL(join(temp, "lib", "index.js")).href}?malformed`);
    assert.throws(() => malformed.apply(ctx), /has no YAML frontmatter/);
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
});
