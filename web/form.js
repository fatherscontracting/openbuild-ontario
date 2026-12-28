"use strict";

const form = document.querySelector("form");
const panel = document.querySelector("#estimate");
const heading = panel.querySelector("h2");
const promptText = panel.querySelector("p");
const results = panel.querySelector("#results");
const errorText = document.querySelector("#error");
const loadZones = form.dataset.operation === "room_schedule" ? setupZones(form) : null;
const labels = {
  net_area: "Net area", net_ft3: "Net in cubic feet", net: "Net",
  allowance: "Waste allowance", gross: "Gross", purchase: "Purchase",
  increments: "Increments", bags: "Bags", cans: "Cans", sheets: "Sheets", packs: "Packs",
  pieces: "Pieces", board_feet: "Board feet", horizontal_area: "Horizontal area",
  slope_multiplier: "Slope multiplier", roof_area: "Roof area",
  cost: "Cost", price: "Selling price", profit: "Profit",
  markup_percent: "Markup", margin_percent: "Margin",
  id: "Zone ID", use: "Reported use", area: "Area", total_area: "Total area",
  fixed_seats: "Fixed seats", plumbing_fixtures: "Plumbing fixtures",
  finish_id: "Finish ID", pack_area: "Area per pack", waste_percent: "Waste rate",
};

function clearEstimate() {
  results.replaceChildren();
  heading.textContent = "Estimate";
  promptText.hidden = false;
  errorText.textContent = "";
  if (loadZones) form.querySelector(".actions").before(errorText);
  errorText.removeAttribute("data-code");
  for (const input of form.querySelectorAll("[aria-invalid]")) {
    input.removeAttribute("aria-invalid");
    input.setAttribute("aria-describedby", "guide");
  }
}

function resultTable(values) {
  const rows = document.createElement("dl");
  for (const [name, [value, symbol]] of Object.entries(values)) {
    const term = document.createElement("dt");
    const amount = document.createElement("dd");
    term.textContent = labels[name];
    amount.dataset.result = name;
    const unit = symbol.replace("2", "²").replace("3", "³");
    const number = value instanceof Fraction ? value.display() : String(value);
    amount.textContent = !symbol || symbol === "1" ? number : number + " " + unit;
    rows.append(term, amount);
  }
  return rows;
}

function inputSummary(fields, values) {
  const summary = document.createElement("p");
  const inputs = Array.from(form.querySelectorAll("label"), label => {
    const raw = fields[label.control.name];
    return raw && label.textContent.replace(/ \(.*\)$/, "") + " " +
      raw + (label.textContent.includes("(%)") ? "%" : "");
  }).filter(Boolean);
  summary.textContent = inputs.join(" · ");
  if (values.purchase) summary.textContent += ". Rounded up once for purchase.";
  return summary;
}

function calculate(example = false) {
  clearEstimate();
  const output = document.createDocumentFragment();
  try {
    if (loadZones) {
      for (const [title, values] of schedule(form)) {
        const subtitle = document.createElement("h3");
        subtitle.textContent = title;
        output.append(subtitle, resultTable(values));
      }
    } else {
      const fields = Object.fromEntries(new FormData(form));
      if (fields.coats !== undefined) fields.coats = fields.coats.trim();
      const values = estimate(form.dataset.operation, fields);
      output.append(inputSummary(fields, values), resultTable(values));
    }
  } catch (error) {
    if (!error.code) throw error;
    const field = error.input || form.elements.namedItem(error.field);
    errorText.dataset.code = error.code;
    errorText.textContent = error.message;
    if (field) {
      if (loadZones) field.closest("fieldset").querySelector("legend").after(errorText);
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", "error guide");
    }
    (field || errorText).focus();
    return;
  }
  results.append(output);
  promptText.hidden = true;
  heading.textContent = example ? "Example estimate" : "Your estimate";
  if (!example) panel.focus();
}

function loadExample() {
  form.reset();
  if (loadZones) loadZones();
  calculate(true);
}

form.addEventListener("input", clearEstimate);
form.addEventListener("submit", event => {
  event.preventDefault();
  calculate();
});
form.querySelector("#example").addEventListener("click", loadExample);
form.hidden = panel.hidden = false;
loadExample();
