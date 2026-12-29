"use strict";

const maxZones = 20;

function setupZones(form) {
  const zones = form.querySelector("#zones");
  const add = form.querySelector("#add");

  function renumber() {
    add.disabled = zones.childElementCount >= maxZones;
    for (const [index, row] of Array.from(zones.children).entries()) {
      row.querySelector("legend").textContent = "Zone " + (index + 1);
      const remove = row.querySelector("button");
      remove.disabled = zones.childElementCount === 1;
      remove.setAttribute("aria-label", "Remove zone " + (index + 1));
    }
  }

  function appendZone(example = false) {
    const row = form.querySelector("template").content.firstElementChild.cloneNode(true);
    if (!example) {
      for (const input of row.querySelectorAll("input")) input.value = "";
    }
    row.querySelector("button").addEventListener("click", () => {
      const neighbor = row.nextElementSibling || row.previousElementSibling;
      row.remove();
      renumber();
      clearEstimate();
      neighbor.querySelector("input").focus();
    });
    zones.append(row);
    renumber();
    return row;
  }

  add.addEventListener("click", () => {
    clearEstimate();
    appendZone().querySelector("input").focus();
  });
  return function loadZones() {
    zones.replaceChildren();
    appendZone(true);
    const second = appendZone(true);
    const values = {id: "B", use: "retail", area: "15 m²", fixed_seats: "3", plumbing_fixtures: ""};
    for (const [name, value] of Object.entries(values)) second.elements.namedItem(name).value = value;
  };
}

function zoneLabel(text) {
  if (!text || text !== text.trim() || [...text].length > 32 ||
      /[\p{C}\p{Z}]/u.test(text.replaceAll(" ", ""))) {
    fail("Use 1–32 printable characters without leading or trailing spaces.");
  }
  return text;
}

function reportedCount(text, minimum) {
  if (text === "") return null;
  if (!/^\d{1,128}$/.test(text) || BigInt(text) < minimum || BigInt(text) > 10n ** 20n) {
    fail("Enter a whole number from " + minimum + " to 10²⁰ or leave blank for unknown.");
  }
  return BigInt(text);
}

// Match Python's case-sensitive Unicode code point order, including non-BMP labels.
function compareLabels(a, b) {
  const left = [...a], right = [...b];
  for (let i = 0; i < Math.min(left.length, right.length); i++) {
    const diff = left[i].codePointAt(0) - right[i].codePointAt(0);
    if (diff) return diff;
  }
  return left.length - right.length;
}

function compareFinish(a, b) {
  return compareLabels(a.id, b.id) || Number(a.pack.subtract(b.pack).n) ||
    Number(a.waste.subtract(b.waste).n);
}

function finishOrder({id, pack, waste, area}) {
  return {
    finish_id: [id, ""], pack_area: [pack, "m2"], waste_percent: [waste, "%"],
    ...order(area, "m2", waste, pack, "packs"),
  };
}

function inventory(seats, fixtures) {
  return {
    fixed_seats: [seats ?? "Unknown", "1"],
    plumbing_fixtures: [fixtures ?? "Unknown", "1"],
  };
}

function schedule(form) {
  const rows = form.querySelectorAll("fieldset");
  if (form.elements.namedItem("request")) {
    fail("Refused: unsupported_design. Offer separate area and seat inventories and ask for use review.");
  }
  if (!rows.length || rows.length > maxZones) fail("Supply 1–20 zones.");
  const rooms = new Map(), groups = [];
  let total = new Fraction(0n), seats = 0n, fixtures = 0n;
  for (const row of rows) {
    let field;
    function get(key) {
      field = row.elements.namedItem(key);
      return field.value;
    }
    function areaInMetres(key) {
      const text = get(key);
      if (key === "area" && !text.trim()) {
        fail("Enter a positive measured area with units (m2 or ft2) for each zone, even when reporting seats.");
      }
      return convert(measure(text, "m2"), "m2");
    }
    try {
      const id = zoneLabel(get("id"));
      if (rooms.has(id)) fail("Zone IDs must be unique.");
      const area = areaInMetres("area");
      const use = zoneLabel(get("use"));
      const fixed = reportedCount(get("fixed_seats"), 1n);
      const plumbing = reportedCount(get("plumbing_fixtures"), 0n);
      total = total.add(area);
      seats = seats === null || fixed === null ? null : seats + fixed;
      fixtures = fixtures === null || plumbing === null ? null : fixtures + plumbing;
      const room = {id: [id, ""], use: [use, ""], area: [area, "m2"], ...inventory(fixed, plumbing)};
      if (get("finish_id") || get("pack_area") || get("waste_percent")) {
        const product = zoneLabel(get("finish_id"));
        const pack = areaInMetres("pack_area");
        const waste = wasteRate(get("waste_percent"));
        if (waste.n > 10n ** 20n * waste.d) fail("Enter at most 10²⁰ percent waste.");
        const finish = {id: product, pack, waste, area};
        Object.assign(room, finishOrder(finish));
        const group = groups.find(item => compareFinish(item, finish) === 0);
        if (group) group.area = group.area.add(area);
        else groups.push(finish);
      }
      rooms.set(id, room);
    } catch (error) {
      error.input = field;
      throw error;
    }
  }
  const result = [["Inventory", {total_area: [total, "m2"], ...inventory(seats, fixtures)}]];
  for (const id of [...rooms.keys()].sort(compareLabels)) {
    const room = rooms.get(id);
    result.push([room.finish_id ? "Zone · separate order" : "Zone", room]);
  }
  for (const group of groups.sort(compareFinish)) result.push(["Grouped order", finishOrder(group)]);
  return result;
}
