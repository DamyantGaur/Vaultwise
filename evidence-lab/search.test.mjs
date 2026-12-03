import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { createSearch } from "../build/evidence-lab/search.mjs";

const corpus = JSON.parse(readFileSync(new URL("../build/evidence-lab/corpus.json", import.meta.url), "utf8"));
const search = createSearch(corpus);

test("the demo build contains only the fictional policy collection", () => {
  assert.equal(corpus.length, 18);
  assert.ok(corpus.every(policy => /^(ben|fin|hr|it|sec)-/.test(policy.id) && policy.sections.length > 0));
});

test("annual leave search returns the original entitlement as the top passage", () => {
  const [hit] = search("How many days of paid annual leave do employees get per year?");
  assert.equal(hit.id, "hr-leave-policy");
  assert.equal(hit.heading, "Annual (Earned) Leave");
  assert.match(hit.text, /24 days of paid annual leave/);
});

test("comparison scopes each side to its own policy", () => {
  for (const id of ["hr-leave-policy", "hr-parental-leave"]) {
    const hits = search("How much paid leave is available?", id);
    assert.ok(hits.length > 0);
    assert.ok(hits.every(hit => hit.id === id));
  }
});

test("no passages are returned for absent keywords, empty input, or an unknown scope", () => {
  assert.deepEqual(search("xylophonic quasar"), []);
  assert.deepEqual(search("and for the"), []);
  assert.deepEqual(search("leave", "missing-policy"), []);
});
