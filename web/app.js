const source = document.querySelector("#source");
const target = document.querySelector("#target");
const output = document.querySelector("#output");
const outputViews = {
  code: output,
  tokens: document.querySelector("#tokens-output"),
  ast: document.querySelector("#ast-output"),
  ir: document.querySelector("#ir-output")
};
const highlight = document.querySelector("#highlight");
const status = document.querySelector("#status");
const compileButton = document.querySelector("#compile");
let activeView = "code";

const examples = {
  hello: "let a = 10;\nlet b = 3;\nprint a + b;\nprint a - b;\nprint a * b;\nprint a / b;",
  loop: "let i = 0;\nwhile (i < 5) {\n  print i;\n  i = i + 1;\n}",
  input: "let value = input();\nprint value * 2;",
  factorial: "let n = 6;\nlet result = 1;\nwhile (n > 1) {\n  result = result * n;\n  n = n - 1;\n}\nprint result;",
  functions: "fn factorial(n: int) -> int {\n  if (n <= 1) { return 1; }\n  else { return n * factorial(n - 1); }\n}\nlet result: int = factorial(6);\nprint result;"
};

async function loadTargets() {
  const response = await fetch("/api/targets");
  const data = await response.json();
  target.replaceChildren();
  for (const name of data.targets) {
    const option = document.createElement("option");
    option.value = name;
    option.textContent = name.toUpperCase();
    target.append(option);
  }
  compile();
}

function escapeHtml(text) {
  return text.replace(/[&<>]/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;"
  })[character]);
}

function updateHighlight() {
  const keywords = "fn|return|let|print|if|else|while|input|int|bool|void";
  const pattern = new RegExp(`(//[^\\n]*|\\b(?:${keywords})\\b|\\b(?:true|false)\\b|\\b\\d+\\b)`, "g");
  let html = "";
  let lastIndex = 0;
  for (const match of source.value.matchAll(pattern)) {
    html += escapeHtml(source.value.slice(lastIndex, match.index));
    const token = match[0];
    const className = token.startsWith("//")
      ? "token-comment"
      : token === "true" || token === "false"
        ? "token-boolean"
        : /^\d+$/.test(token) ? "token-number" : "token-keyword";
    html += `<span class="${className}">${escapeHtml(token)}</span>`;
    lastIndex = match.index + token.length;
  }
  html += escapeHtml(source.value.slice(lastIndex));
  highlight.innerHTML = html + (source.value.endsWith("\n") ? " " : "");
}

function selectView(name) {
  activeView = name;
  for (const [viewName, element] of Object.entries(outputViews)) {
    element.hidden = viewName !== name;
  }
  for (const tab of document.querySelectorAll(".tab")) {
    const selected = tab.dataset.view === name;
    tab.classList.toggle("active", selected);
    tab.setAttribute("aria-selected", String(selected));
  }
}

async function compile() {
  compileButton.disabled = true;
  status.className = "status";
  status.textContent = "Compiling...";

  try {
    const response = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: source.value, target: target.value, include: ["tokens", "ast", "ir"] })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);

    output.textContent = data.code;
    outputViews.tokens.textContent = JSON.stringify(data.tokens, null, 2);
    outputViews.ast.textContent = data.ast;
    outputViews.ir.textContent = data.ir;
    status.className = "status success";
    status.textContent = "Compiled successfully";
  } catch (error) {
    output.textContent = "";
    outputViews.tokens.textContent = "";
    outputViews.ast.textContent = "";
    outputViews.ir.textContent = "";
    status.className = "status error";
    status.textContent = error.message;
  } finally {
    compileButton.disabled = false;
  }
}

compileButton.addEventListener("click", compile);
for (const tab of document.querySelectorAll(".tab")) {
  tab.addEventListener("click", () => selectView(tab.dataset.view));
}

source.addEventListener("keydown", (event) => {
  if (event.key === "Tab") {
    event.preventDefault();
    const start = source.selectionStart;
    source.setRangeText("  ", start, source.selectionEnd, "end");
  }
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) compile();
});
source.addEventListener("input", updateHighlight);
source.addEventListener("scroll", () => {
  highlight.scrollTop = source.scrollTop;
  highlight.scrollLeft = source.scrollLeft;
});

document.querySelector("#example").addEventListener("change", (event) => {
  if (examples[event.target.value]) source.value = examples[event.target.value];
});

document.querySelector("#copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(outputViews[activeView].textContent);
  status.className = "status success";
  status.textContent = "Copied to clipboard";
});

document.querySelector("#download").addEventListener("click", () => {
  const extensions = {
    python: "py", c: "c", cpp: "cpp", java: "java",
    javascript: "js", typescript: "ts", php: "php"
  };
  const extension = activeView === "tokens" ? "json" : activeView === "code"
    ? extensions[target.value] || "txt" : "txt";
  const blob = new Blob([outputViews[activeView].textContent], { type: "text/plain" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `output.${extension}`;
  link.click();
  URL.revokeObjectURL(link.href);
});

updateHighlight();
selectView("code");
loadTargets();
