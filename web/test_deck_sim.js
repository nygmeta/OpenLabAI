/*
 * Tests for the JavaScript engine of the deck simulator (web/deck_sim.js).
 *
 * Run:  node web/test_deck_sim.js
 * Exits non-zero on failure.
 *
 * Runs the shared cases in simulator/cases.json, the same file that
 * simulator/test_deck_sim.py runs through the Python engine, so the browser page
 * and the Python engine must give the same answers.
 */
"use strict";
var fs = require("fs");
var path = require("path");
var sim = require("./deck_sim.js");
var deck = require("./example_starlet_deck.js");

var root = path.resolve(__dirname, "..");
var doc = JSON.parse(fs.readFileSync(path.join(root, "simulator", "cases.json"), "utf8"));
var stored = JSON.parse(fs.readFileSync(path.join(root, "simulator", "example_starlet_deck.json"), "utf8"));
var checks = 0, failures = [];

function check(condition, message) {
  checks += 1;
  if (!condition) { failures.push(message); console.log("FAIL: " + message); }
}

check(JSON.stringify(deck) === JSON.stringify(stored), "the deck used by the browser page equals the stored deck");

doc.cases.forEach(function (c) {
  var state = sim.newState(deck), ok = true;
  (c.setup || []).forEach(function (m) {
    var r = sim.checkMove(deck, state, m);
    if (!r.ok) { ok = false; check(false, c.name + ": setup move refused: " + r.message); }
    state = sim.applyMove(state, m, r);
  });
  if (!ok) { return; }
  var before = JSON.stringify(state);
  var res = sim.checkMove(deck, state, c.move), e = c.expect;
  check(JSON.stringify(state) === before, c.name + ": checkMove changed the state");
  check(res.code === e.code, c.name + ": code " + res.code + ", expected " + e.code);
  check(res.category === e.category, c.name + ": category " + res.category);
  check(res.ok === (e.code === "OK"), c.name + ": ok flag does not match the code");
  check(res.hit === e.hit, c.name + ": hit " + res.hit + ", expected " + e.hit);
  if (e.clearance !== undefined) {
    check(res.numbers.clearance !== undefined && Math.abs(res.numbers.clearance - e.clearance) < 0.05,
      c.name + ": clearance " + res.numbers.clearance + ", expected " + e.clearance);
  }
  if (e.after) {
    check(res.after && res.after.site === e.after.site && res.after.rot === e.after.rot,
      c.name + ": after " + JSON.stringify(res.after));
  }
  var failed = res.checks.filter(function (k) { return k.status === "fail"; });
  check(res.checks.length === sim.CHECKS.length && failed.length === (res.ok ? 0 : 1), c.name + ": check list is malformed");
  check(!!res.message, c.name + ": no message");
});

var script = sim.checkScript(deck, [
  { plate: "dilution_plate", to: "plates_3" },
  { plate: "assay_plate", to: "plates_3" },
  { plate: "stock_plate", to: "plates_5" }
]);
check(!script.ok && script.results.length === 2 && script.results[1].code === "E_DEST_OCCUPIED",
  "a script stops at the first refused move");

var blocked = JSON.parse(JSON.stringify(deck));
blocked.solids.push({ id: "clip", label: "a clip left in the tray", kind: "device", box: [700, 300, 190, 710, 310, 196] });
var placed = sim.checkMove(blocked, sim.newState(blocked), { plate: "dilution_plate", to: "tray_1", pickup_direction: "left" });
check(placed.code === "E_PLACE_COLLISION" && placed.hit === "clip",
  "a plate set down on an object left in the nest is a collision, got " + placed.code);

if (failures.length) {
  console.log("\n" + failures.length + " of " + checks + " checks failed");
  process.exit(1);
}
console.log("OK — " + checks + " checks passed");
