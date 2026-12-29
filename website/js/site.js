(() => {
  "use strict";

  const toggle = document.querySelector(".menu-toggle");
  const nav = document.querySelector(".main-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", String(open));
      nav.classList.toggle("is-open", open);
    });
  }

  const runButton = document.querySelector("#run-playground");
  const editor = document.querySelector("#playground-code");
  const output = document.querySelector("#playground-output");
  if (runButton && editor && output) {
    runButton.addEventListener("click", () => {
      const values = new Map();
      const lines = [];
      try {
        for (const [index, rawLine] of editor.value.split(/\r?\n/).entries()) {
          const line = rawLine.trim();
          if (!line || line.startsWith("#")) continue;
          let match = line.match(/^remember\s+([A-Za-z_]\w*)\s+as\s+(.+)$/i);
          if (match) {
            if (values.has(match[1])) throw new Error(`Line ${index + 1}: "${match[1]}" is already declared.`);
            values.set(match[1], readValue(match[2], values, index + 1));
            continue;
          }
          match = line.match(/^show\s+(.+)$/i);
          if (match) {
            lines.push(format(readValue(match[1], values, index + 1)));
            continue;
          }
          throw new Error(`Line ${index + 1}: this preview supports "remember" and "show" statements only.`);
        }
        output.textContent = lines.join("\n") || "(program finished with no output)";
      } catch (error) {
        output.textContent = `STAR preview stopped: ${error.message}`;
      }
    });
  }

  function readValue(source, values, lineNumber) {
    const text = source.trim();
    const quote = text[0];
    if ((quote === '"' || quote === "'") && text.at(-1) === quote) {
      const raw = text.slice(1, -1);
      return raw.replace(/\\([\\'"nrt])/g, (_, escaped) => ({
        "\\": "\\", "'": "'", '"': '"', n: "\n", r: "\r", t: "\t"
      })[escaped]).replace(/\$\{([A-Za-z_]\w*)\}/g, (_, name) => {
        if (!values.has(name)) throw new Error(`Line ${lineNumber}: "${name}" has not been declared.`);
        return format(values.get(name));
      });
    }
    if (/^-?\d+(?:\.\d+)?$/.test(text)) return Number(text);
    if (text === "yes") return true;
    if (text === "no") return false;
    if (text === "nothing") return null;
    if (/^[A-Za-z_]\w*$/.test(text)) {
      if (!values.has(text)) throw new Error(`Line ${lineNumber}: "${text}" has not been declared.`);
      return values.get(text);
    }
    throw new Error(`Line ${lineNumber}: the preview couldn't read "${text}" as a supported value.`);
  }

  function format(value) {
    if (value === null) return "nothing";
    if (value === true) return "yes";
    if (value === false) return "no";
    return String(value);
  }
})();
