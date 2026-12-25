const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../js/site.js"), "utf8");
const projectPage = fs.readFileSync(path.join(__dirname, "../projects.html"), "utf8");
const ideaPage = fs.readFileSync(path.join(__dirname, "../project-ideas.html"), "utf8");

test("portfolio has 50 cards with the game engine before the AI Game Builder capstone", () => {
  const cards = [...projectPage.matchAll(/<a class="card" href="([^"]+)">[\s\S]*?<span class="project-number">BUILD (\d+)/g)];
  assert.equal(cards.length, 50);
  assert.deepEqual(cards.map(([, , buildNumber]) => Number(buildNumber)), Array.from({ length: 50 }, (_, i) => i + 1));
  assert.match(cards[48][1], /#modular-game-engine$/);
  assert.match(cards[49][1], /projects\/ai-game-builder\.html$/);
  assert.equal([...ideaPage.matchAll(/class="idea-detail"/g)].length, 41);
});

function createPreview() {
  const editor = { value: "", addEventListener(_name, handler) { this.run = handler; } };
  const button = { addEventListener(_name, handler) { this.click = handler; } };
  const output = { textContent: "" };
  const document = {
    querySelector(selector) {
      return {
        ".menu-toggle": null,
        ".main-nav": null,
        "#run-playground": button,
        "#playground-code": editor,
        "#playground-output": output
      }[selector] || null;
    }
  };
  vm.runInNewContext(source, { document });
  return {
    run(code) {
      editor.value = code;
      button.click();
      return output.textContent;
    }
  };
}

test("browser preview handles declarations and string interpolation", () => {
  const preview = createPreview();
  assert.equal(preview.run(
    'remember name as "Ada"\nremember score as 100\nshow "Hello, ${name}!"\nshow score'
  ), "Hello, Ada!\n100");
});

test("browser preview reports unsupported syntax instead of implying it ran", () => {
  const preview = createPreview();
  assert.match(preview.run("repeat (3) times\nshow 1\nend"), /supports "remember" and "show" statements only/);
});

test("browser preview identifies unknown interpolation names", () => {
  const preview = createPreview();
  assert.match(preview.run('show "${missing}"'), /"missing" has not been declared/);
});
