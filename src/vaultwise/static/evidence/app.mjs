import { createSearch } from "./search.mjs";

const $ = id => document.getElementById(id);
const form = $("search");
const query = $("query");
const scope = $("scope");
const compare = $("compare");
const status = $("status");
const results = $("results");

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function showColumn(title, hits) {
  const column = element("section", "", "column");
  column.append(element("h2", title));
  if (!hits.length) column.append(element("p", "No matching passage. Try a policy term or a shorter search.", "empty"));
  for (const hit of hits) {
    const card = element("article", "", "passage");
    card.append(element("p", hit.title, "source"), element("h3", hit.heading), element("blockquote", hit.text));
    card.append(element("p", `Matched terms: ${hit.matched.join(", ")}`, "matches"));
    column.append(card);
  }
  results.append(column);
}

const examples = {
  annual: {question: "How many days of paid annual leave do employees get per year?", left: "hr-leave-policy"},
  compare: {question: "How much paid leave is available?", left: "hr-leave-policy", right: "hr-parental-leave"},
  mfa: {question: "What if I lost my MFA phone?", left: "it-mfa-and-access"},
};

async function start() {
  const response = await fetch("./corpus.json");
  if (!response.ok) throw new Error("The sample policy corpus could not be loaded.");
  const corpus = await response.json();
  const titles = new Map(corpus.map(policy => [policy.id, policy.title]));
  for (const [id, title] of titles) {
    scope.add(new Option(title, id));
    compare.add(new Option(title, id));
  }
  const search = createSearch(corpus);
  status.textContent = `${corpus.length} sample policies ready to search.`;
  $("run").disabled = false;
  form.addEventListener("submit", event => {
    event.preventDefault();
    const question = query.value.trim();
    results.replaceChildren();
    if (!question) {
      status.textContent = "Enter a question or policy keyword.";
      query.focus();
      return;
    }
    if (compare.value && (!scope.value || compare.value === scope.value)) {
      status.textContent = "Choose two different policies to compare.";
      scope.focus();
      return;
    }
    const left = search(question, scope.value);
    const right = compare.value ? search(question, compare.value) : [];
    results.classList.toggle("comparison", Boolean(compare.value));
    showColumn(titles.get(scope.value) ?? "All sample policies", left);
    if (compare.value) showColumn(titles.get(compare.value), right);
    const count = left.length + right.length;
    status.textContent = count ? `${count} ranked ${count === 1 ? "passage" : "passages"} shown.` : "No matching passages.";
  });
  document.querySelectorAll("[data-example]").forEach(button => {
    button.addEventListener("click", () => {
      const example = examples[button.dataset.example];
      query.value = example.question;
      scope.value = example.left;
      compare.value = example.right ?? "";
      form.requestSubmit();
    });
  });
}

start().catch(() => {
  status.textContent = "The sample policies could not be loaded. Reload the page to retry.";
});
