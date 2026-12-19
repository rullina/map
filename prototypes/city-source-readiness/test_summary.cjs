"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const html = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
const getScript = id => html.match(new RegExp('<script id="' + id + '">([\\s\\S]+?)</script>'))[1];
const logic = getScript("summary-logic");
const resultFrom = expression => JSON.parse(vm.runInNewContext(logic + "\nJSON.stringify(" + expression + ")"));

test("all six demo records are counted once and four states differ", () => {
  const counts = resultFrom("summarize(EXAMPLE)");
  assert.deepEqual(counts, { verified: 2, stale: 1, unchecked: 2, noData: 1 });
  assert.equal(Object.values(counts).reduce((a, b) => a + b), 6);
});

test("the exact 90-day UTC boundary is verified; 91 days is stale", () => {
  const row = iso => JSON.stringify([{ hasData: true, checkedOn: iso }]);
  assert.equal(resultFrom("summarize(" + row("2029-12-01") + ")").verified, 1);
  assert.equal(resultFrom("summarize(" + row("2029-11-30") + ")").stale, 1);
  assert.equal(resultFrom('dayNumber("2030-03-01") - dayNumber("2029-12-01")'), 90);
});

test("an empty registry and a row with missing metadata are different", () => {
  assert.deepEqual(resultFrom("summarize([])"), { verified: 0, stale: 0, unchecked: 0, noData: 0 });
  assert.equal(resultFrom("summarize([{hasData:false,checkedOn:null}])").noData, 1);
  assert.equal(resultFrom("summarize([{hasData:true,checkedOn:null}])").unchecked, 1);
});

test("invalid, future, and contradictory review dates cannot count as verified", () => {
  for (const row of [
    { hasData: true, checkedOn: "2030-02-30" },
    { hasData: true, checkedOn: "2030-03-02" },
    { hasData: true, checkedOn: "2030-2-1" },
    { hasData: false, checkedOn: "2030-03-01" }
  ]) {
    assert.throws(() => resultFrom("summarize(" + JSON.stringify([row]) + ")"));
  }
});

test("the HTML scripts render and restore both scenes through the actual change handler", () => {
  const nodes = new Map();
  for (const id of ["empty", "scenario", "summary", "verified", "stale", "unchecked", "noData"]) {
    assert.match(html, new RegExp('id="' + id + '"'));
    nodes.set("#" + id, {
      checked: false,
      hidden: true,
      textContent: "",
      addEventListener(event, callback) { this[event] = callback; }
    });
  }
  vm.runInNewContext(logic + "\n" + getScript("summary-ui"), {
    document: { querySelector(selector) { return nodes.get(selector); } }
  });
  const readCounts = () => ["verified", "stale", "unchecked", "noData"]
    .map(id => nodes.get("#" + id).textContent);
  assert.deepEqual(readCounts(), ["2", "1", "2", "1"]);
  assert.equal(nodes.get("#scenario").hidden, false);
  assert.equal(nodes.get("#summary").textContent, "Всего записей: 6.");
  nodes.get("#empty").checked = true;
  nodes.get("#empty").change();
  assert.deepEqual(readCounts(), ["0", "0", "0", "0"]);
  assert.equal(nodes.get("#summary").textContent, "Нет записей для оценки.");
  nodes.get("#empty").checked = false;
  nodes.get("#empty").change();
  assert.deepEqual(readCounts(), ["2", "1", "2", "1"]);
});

test("the page has no network dependencies and provides labels and a live summary", () => {
  assert.doesNotMatch(html, /(?:https?:\/\/|\b(?:src|href)\s*=|\bfetch\s*\(|\bXMLHttpRequest\b|<iframe\b)/i);
  assert.match(html, /default-src 'none'/);
  assert.match(html, /<label id="scenario"[^>]*><input id="empty" type="checkbox">/);
  assert.match(html, /role="status" aria-live="polite" aria-atomic="true"/);
});
