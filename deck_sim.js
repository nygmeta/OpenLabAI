/*
 * OpenLabAI deck simulator, checking engine (JavaScript).
 *
 * Checks one planned plate move on a box model of a liquid-handler deck and says
 * whether it would pass, and if not, why: a collision, a broken rule, or a move
 * the gripper cannot make. simulator/deck_sim.py is the same engine in Python.
 * Both are run against simulator/cases.json, so they must give the same answers.
 *
 * This is a model. It is not Hamilton software, it is not connected to an
 * instrument, and it has not been compared with one.
 */
(function (root) {
  "use strict";

  var VERSION = "0.1.0";
  var EPS = 0.01;
  var DIRECTIONS = ["front", "back", "left", "right"];
  var ARMS = ["iswap", "core"];

  // Turn applied to the plate, in degrees, for (pickup direction, drop direction).
  // Same table as PyLabRobot's LiquidHandler.drop_resource.
  var TURN = {
    "front>front": 0, "back>back": 0, "left>left": 0, "right>right": 0,
    "front>right": 90, "right>back": 90, "back>left": 90, "left>front": 90,
    "front>back": 180, "back>front": 180, "left>right": 180, "right>left": 180,
    "right>front": 270, "back>right": 270, "left>back": 270, "front>left": 270
  };

  var CHECKS = [
    ["input", "The move names a plate, a site and a gripper that exist"],
    ["arm", "The gripper can make this move"],
    ["limits", "The travel height is one the instrument accepts"],
    ["state", "The destination is free"],
    ["fit", "The plate arrives the right way round for the site"],
    ["pickup", "The gripper reaches the plate without touching anything else"],
    ["travel", "Nothing is in the way at the travel height"],
    ["place", "The plate fits where it is set down"],
    ["release", "The gripper lets go without touching anything else"]
  ];

  function r1(v) { return Math.round(v * 10) / 10; }

  function byId(list, id) {
    for (var i = 0; i < list.length; i++) { if (list[i].id === id) { return list[i]; } }
    return null;
  }

  function newState(deck) {
    var plates = {};
    deck.plates.forEach(function (p) { plates[p.id] = { site: p.site, rot: p.rot || 0 }; });
    return { plates: plates };
  }

  function copyState(state) {
    var plates = {};
    Object.keys(state.plates).forEach(function (k) {
      plates[k] = { site: state.plates[k].site, rot: state.plates[k].rot };
    });
    return { plates: plates };
  }

  // Size of a plate along deck x and y for a rotation of 0, 90, 180 or 270 degrees.
  function footprint(plate, rot) {
    return (rot % 180 === 0) ? [plate.size[0], plate.size[1]] : [plate.size[1], plate.size[0]];
  }

  // Box [x0, y0, z0, x1, y1, z1] of a plate resting on a site with a given rotation.
  function boxOnSite(deck, plateId, siteId, rot) {
    var plate = byId(deck.plates, plateId), site = byId(deck.sites, siteId);
    var f = footprint(plate, rot);
    var z0 = site.z - (site.sink[plate.type] || 0);
    return [site.x, site.y, z0, site.x + f[0], site.y + f[1], z0 + plate.size[2]];
  }

  function plateBox(deck, state, plateId) {
    var s = state.plates[plateId];
    return boxOnSite(deck, plateId, s.site, s.rot);
  }

  function overlap(a, b) {
    return a[0] < b[3] - EPS && b[0] < a[3] - EPS &&
           a[1] < b[4] - EPS && b[1] < a[4] - EPS &&
           a[2] < b[5] - EPS && b[2] < a[5] - EPS;
  }

  function overlapXY(a, b) {
    return a[0] < b[3] - EPS && b[0] < a[3] - EPS && a[1] < b[4] - EPS && b[1] < a[4] - EPS;
  }

  // Everything a moving plate or gripper could touch: fixed objects and the other plates.
  function obstacles(deck, state, movingId) {
    var list = deck.solids.map(function (s) { return { id: s.id, label: s.label, box: s.box }; });
    deck.plates.forEach(function (p) {
      if (p.id !== movingId) { list.push({ id: p.id, label: p.label, box: plateBox(deck, state, p.id) }); }
    });
    return list;
  }

  // Which deck axis the two fingers close along.
  function clampAxis(arm, direction) {
    if (arm === "core") { return "y"; }
    return (direction === "front" || direction === "back") ? "x" : "y";
  }

  // The gripper around a plate box: two fingers and the bar that joins them.
  function gripperBoxes(model, box, axis) {
    var gap = model.open_extra / 2, t = model.finger_thickness, w = model.finger_width;
    var top = box[5], gripZ = top - model.pickup_from_top;
    var zLow = gripZ - model.finger_below_grip, zBar = top + 1, zHigh = zBar + model.hand_height;
    var cx = (box[0] + box[3]) / 2, cy = (box[1] + box[4]) / 2;
    if (axis === "x") {
      return [
        { part: "finger", box: [box[0] - gap - t, cy - w / 2, zLow, box[0] - gap, cy + w / 2, zBar] },
        { part: "finger", box: [box[3] + gap, cy - w / 2, zLow, box[3] + gap + t, cy + w / 2, zBar] },
        { part: "hand", box: [box[0] - gap - t, cy - w / 2, zBar, box[3] + gap + t, cy + w / 2, zHigh] }
      ];
    }
    return [
      { part: "finger", box: [cx - w / 2, box[1] - gap - t, zLow, cx + w / 2, box[1] - gap, zBar] },
      { part: "finger", box: [cx - w / 2, box[4] + gap, zLow, cx + w / 2, box[4] + gap + t, zBar] },
      { part: "hand", box: [cx - w / 2, box[1] - gap - t, zBar, cx + w / 2, box[4] + gap + t, zHigh] }
    ];
  }

  function firstHit(parts, obs) {
    for (var i = 0; i < parts.length; i++) {
      for (var j = 0; j < obs.length; j++) {
        if (overlap(parts[i].box, obs[j].box)) { return { part: parts[i].part, obstacle: obs[j] }; }
      }
    }
    return null;
  }

  function sidesText(axis) {
    return axis === "x" ? "the left and right ends of the plate" : "the front and back sides of the plate";
  }

  /*
   * Check one move. move = { plate, to, arm, pickup_direction, drop_direction, traverse_height }.
   * Returns { ok, code, category, message, checks, hit, numbers, turn, after, pose }.
   */
  function checkMove(deck, state, move) {
    var model = deck.model, limits = deck.limits;
    var res = { ok: false, code: "", category: "", message: "", hit: null, numbers: {}, turn: 0,
                after: null, pose: null, checks: [], engine: VERSION };
    var status = {};
    function finish(failed, code, category, message, hit) {
      var reached = true;
      res.checks = CHECKS.map(function (c) {
        var st = "skipped";
        if (reached) { st = (c[0] === failed) ? "fail" : "pass"; }
        if (c[0] === failed) { reached = false; }
        return { id: c[0], label: c[1], status: st, detail: status[c[0]] || "" };
      });
      res.ok = !failed; res.code = code; res.category = category; res.message = message;
      res.hit = hit || null;
      return res;
    }

    // 1. input
    var arm = move.arm || "iswap";
    var pick = move.pickup_direction || "front", drop = move.drop_direction || pick;
    var h = (move.traverse_height === undefined || move.traverse_height === null)
      ? limits.traverse_default : Number(move.traverse_height);
    var plate = byId(deck.plates, move.plate), site = byId(deck.sites, move.to);
    if (!plate || !state.plates[move.plate]) {
      return finish("input", "E_INPUT", "input", "There is no plate named \"" + move.plate + "\" on this deck.");
    }
    if (!site) {
      return finish("input", "E_INPUT", "input", "There is no site named \"" + move.to + "\" on this deck.");
    }
    if (ARMS.indexOf(arm) < 0 || DIRECTIONS.indexOf(pick) < 0 || DIRECTIONS.indexOf(drop) < 0 || !isFinite(h)) {
      return finish("input", "E_INPUT", "input",
        "The travel height must be a number, the gripper iswap or core, and each direction front, back, left or right.");
    }
    var cur = state.plates[move.plate], from = byId(deck.sites, cur.site);
    var turn = TURN[pick + ">" + drop];
    res.turn = turn;
    res.numbers.traverse_height = h;

    // 2. arm
    if (arm === "core" && turn !== 0) {
      status.arm = "needs a turn of " + turn + " degrees";
      return finish("arm", "E_ARM_CANNOT_ROTATE", "not_possible",
        "The CO-RE gripper cannot turn a plate, and this move needs a turn of " + turn +
        " degrees. Use the rotating gripper for it.");
    }

    // 3. limits
    if (!(h > 0 && h < limits.traverse_max_exclusive)) {
      status.limits = h + " mm requested";
      return finish("limits", "E_TRAVERSE_LIMIT", "not_possible",
        "The instrument accepts a travel height above 0 and below " + limits.traverse_max_exclusive +
        " mm. " + h + " mm was requested.");
    }
    status.limits = h + " mm";

    // 4. state
    if (cur.site === site.id) {
      return finish("state", "E_SAME_SITE", "rule", plate.label + " is already at " + site.label + ".");
    }
    var holder = null;
    Object.keys(state.plates).forEach(function (k) { if (state.plates[k].site === site.id) { holder = k; } });
    if (holder) {
      status.state = "holds " + byId(deck.plates, holder).label;
      return finish("state", "E_DEST_OCCUPIED", "rule",
        site.label + " already holds " + byId(deck.plates, holder).label + ".", holder);
    }

    // 5. fit
    var rotAfter = (cur.rot + turn) % 360;
    var f = footprint(plate, rotAfter), tol = model.fit_tolerance;
    if (Math.abs(f[0] - site.size[0]) > tol || Math.abs(f[1] - site.size[1]) > tol) {
      status.fit = r1(f[0]) + " x " + r1(f[1]) + " mm plate, " + r1(site.size[0]) + " x " + r1(site.size[1]) + " mm site";
      return finish("fit", "E_ORIENTATION", "rule",
        "The plate would arrive the wrong way round. It would measure " + r1(f[0]) + " x " + r1(f[1]) +
        " mm (left to right x front to back) at a site that is " + r1(site.size[0]) + " x " + r1(site.size[1]) + " mm.");
    }
    status.fit = turn === 0 ? "no turn needed" : "turned " + turn + " degrees on the way";

    var obs = obstacles(deck, state, plate.id);
    var srcBox = plateBox(deck, state, plate.id);
    var dstBox = boxOnSite(deck, plate.id, site.id, rotAfter);
    var axisPick = clampAxis(arm, pick), axisDrop = clampAxis(arm, drop);
    res.pose = { from: from.id, to: site.id, srcBox: srcBox, dstBox: dstBox, axisPick: axisPick, axisDrop: axisDrop,
                 rotBefore: cur.rot, rotAfter: rotAfter, traverse: h, failStage: null };

    // 6. pickup
    var hit = firstHit(gripperBoxes(model, srcBox, axisPick), obs);
    if (hit) {
      res.pose.failStage = "pickup";
      return finish("pickup", "E_GRIP_COLLISION_PICKUP", "collision",
        "Collision at the pickup: the gripper " + hit.part + " would hit " + hit.obstacle.label +
        ". The fingers close on " + sidesText(axisPick) + ".", hit.obstacle.id);
    }
    status.pickup = "fingers on " + sidesText(axisPick);

    // 7. travel. The plate may take any direct route inside the rectangle between the
    // two sites, so everything under that rectangle has to be cleared.
    var extra = model.open_extra / 2 + model.finger_thickness, hx, hy;
    if (turn === 0) {
      hx = (srcBox[3] - srcBox[0]) / 2 + (axisPick === "x" ? extra : 0);
      hy = (srcBox[4] - srcBox[1]) / 2 + (axisPick === "y" ? extra : 0);
    } else {
      hx = hy = Math.sqrt(Math.pow(plate.size[0], 2) + Math.pow(plate.size[1], 2)) / 2 + extra;
    }
    var c0 = [(srcBox[0] + srcBox[3]) / 2, (srcBox[1] + srcBox[4]) / 2];
    var c1 = [(dstBox[0] + dstBox[3]) / 2, (dstBox[1] + dstBox[4]) / 2];
    var env = [Math.min(c0[0], c1[0]) - hx, Math.min(c0[1], c1[1]) - hy, 0,
               Math.max(c0[0], c1[0]) + hx, Math.max(c0[1], c1[1]) + hy, 0];
    var underside = Math.min(h + model.pickup_from_top - plate.size[2], h - model.finger_below_grip);
    var lowest = null;
    obs.forEach(function (o) {
      if (!overlapXY(env, o.box)) { return; }
      var gap = underside - o.box[5];
      if (lowest === null || gap < lowest.gap) { lowest = { gap: gap, obstacle: o }; }
    });
    res.pose.envelope = env; res.pose.underside = underside;
    res.numbers.underside = r1(underside);
    if (lowest) { res.numbers.clearance = r1(lowest.gap); res.numbers.clearance_over = lowest.obstacle.label; }
    if (lowest && lowest.gap < 0) {
      res.pose.failStage = "travel";
      status.travel = r1(-lowest.gap) + " mm too low";
      return finish("travel", "E_PATH_COLLISION", "collision",
        "Collision on the way: at a travel height of " + h + " mm the underside of the plate is " +
        r1(-lowest.gap) + " mm below the top of " + lowest.obstacle.label + ".", lowest.obstacle.id);
    }
    if (lowest && lowest.gap < model.clearance_margin) {
      res.pose.failStage = "travel";
      status.travel = r1(lowest.gap) + " mm clearance";
      return finish("travel", "E_CLEARANCE", "rule",
        "Too close: the plate would pass " + r1(lowest.gap) + " mm above " + lowest.obstacle.label +
        ". The rule is at least " + model.clearance_margin + " mm.", lowest.obstacle.id);
    }
    status.travel = lowest ? r1(lowest.gap) + " mm above " + lowest.obstacle.label : "nothing under the route";

    // 8. place
    for (var i = 0; i < obs.length; i++) {
      if (overlap(dstBox, obs[i].box)) {
        res.pose.failStage = "place";
        return finish("place", "E_PLACE_COLLISION", "collision",
          "Collision at the destination: set down at " + site.label + ", the plate would overlap " +
          obs[i].label + ".", obs[i].id);
      }
    }

    // 9. release
    hit = firstHit(gripperBoxes(model, dstBox, axisDrop), obs);
    if (hit) {
      res.pose.failStage = "release";
      return finish("release", "E_GRIP_COLLISION_DROP", "collision",
        "Collision at the destination: the gripper " + hit.part + " would hit " + hit.obstacle.label +
        ". The fingers close on " + sidesText(axisDrop) + ".", hit.obstacle.id);
    }
    status.release = "fingers on " + sidesText(axisDrop);

    res.after = { site: site.id, rot: rotAfter };
    return finish(null, "OK", "pass",
      "No collision and no broken rule." + (lowest ? " The plate passes " + r1(lowest.gap) + " mm above " +
      lowest.obstacle.label + ", the highest object under its route." : ""));
  }

  function applyMove(state, move, result) {
    var next = copyState(state);
    if (result.ok) { next.plates[move.plate] = { site: result.after.site, rot: result.after.rot }; }
    return next;
  }

  // Check a list of moves in order. Stops at the first move that is refused.
  function checkScript(deck, moves, state) {
    var st = state ? copyState(state) : newState(deck), results = [];
    for (var i = 0; i < moves.length; i++) {
      var r = checkMove(deck, st, moves[i]);
      results.push(r);
      if (!r.ok) { break; }
      st = applyMove(st, moves[i], r);
    }
    return { ok: results.length === moves.length && results.every(function (r) { return r.ok; }),
             results: results, state: st };
  }

  var api = { VERSION: VERSION, CHECKS: CHECKS, DIRECTIONS: DIRECTIONS, ARMS: ARMS, TURN: TURN,
              newState: newState, copyState: copyState, footprint: footprint, boxOnSite: boxOnSite,
              plateBox: plateBox, clampAxis: clampAxis, gripperBoxes: gripperBoxes,
              checkMove: checkMove, applyMove: applyMove, checkScript: checkScript };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; }
  root.OpenLabAISim = api;
})(typeof window !== "undefined" ? window : globalThis);
