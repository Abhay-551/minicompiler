const source = document.querySelector("#source");
const target = document.querySelector("#target");
const output = document.querySelector("#output");
const status = document.querySelector("#status");
const outputLabel = document.querySelector("#output-label");
const compileButton = document.querySelector("#compile");

const examples = {
  hello: "let a = 10;\nlet b = 3;\nprint a + b;\nprint a - b;\nprint a * b;\nprint a / b;",
  loop: "let i = 0;\nwhile (i < 5) {\n  print i;\n  i = i + 1;\n}",
  input: "let value = input();\nprint value * 2;",
  factorial: "let n = 6;\nlet result = 1;\nwhile (n > 1) {\n  result = result * n;\n  n = n - 1;\n}\nprint result;"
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

async function compile() {
  const include = [];
  if (document.querySelector("#show-tokens").checked) include.push("tokens");
  if (document.querySelector("#show-ast").checked) include.push("ast");

  compileButton.disabled = true;
  status.className = "status";
  status.textContent = "Compiling...";

  try {
    const response = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: source.value, target: target.value, include })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);

    let text = data.code;
    if (data.tokens) text += "\n\n// TOKENS\n" + JSON.stringify(data.tokens, null, 2);
    if (data.ast) text += "\n\n# AST\n" + data.ast;
    output.textContent = text;
    outputLabel.textContent = `Generated ${target.value.toUpperCase()}`;
    status.className = "status success";
    status.textContent = "Compiled successfully";
  } catch (error) {
    output.textContent = "";
    status.className = "status error";
    status.textContent = error.message;
  } finally {
    compileButton.disabled = false;
  }
}

compileButton.addEventListener("click", compile);
source.addEventListener("keydown", (event) => {
  if (event.key === "Tab") {
    event.preventDefault();
    const start = source.selectionStart;
    source.setRangeText("  ", start, source.selectionEnd, "end");
  }
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) compile();
});

document.querySelector("#example").addEventListener("change", (event) => {
  if (examples[event.target.value]) source.value = examples[event.target.value];
});

document.querySelector("#copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(output.textContent);
  status.className = "status success";
  status.textContent = "Copied to clipboard";
});

document.querySelector("#download").addEventListener("click", () => {
  const extensions = {
    python: "py", c: "c", cpp: "cpp", java: "java",
    javascript: "js", typescript: "ts", php: "php"
  };
  const blob = new Blob([output.textContent], { type: "text/plain" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `output.${extensions[target.value] || "txt"}`;
  link.click();
  URL.revokeObjectURL(link.href);
});

document.querySelector("#show-tokens").addEventListener("change", compile);
document.querySelector("#show-ast").addEventListener("change", compile);
loadTargets();
