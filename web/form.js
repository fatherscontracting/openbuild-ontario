"use strict";

const form = document.querySelector("form");
const panel = document.querySelector("#estimate");
const heading = panel.querySelector("h2");
const promptText = panel.querySelector("p");
const rows = panel.querySelector("dl");
const errorText = document.querySelector("#error");
const labels = {
  net_area: "Net area", net_ft3: "Net in cubic feet", net: "Net",
  allowance: "Waste allowance", gross: "Gross", purchase: "Purchase",
  increments: "Increments", bags: "Bags", cans: "Cans", sheets: "Sheets", packs: "Packs",
};

function clearEstimate() {
  rows.replaceChildren();
  heading.textContent = "Estimate";
  promptText.hidden = false;
  errorText.textContent = "";
  errorText.removeAttribute("data-code");
  for (const input of form.querySelectorAll("[aria-invalid]")) {
    input.removeAttribute("aria-invalid");
    input.setAttribute("aria-describedby", "guide");
  }
}

function calculate(example = false) {
  clearEstimate();
  const fields = Object.fromEntries(new FormData(form));
  fields.waste_percent = fields.waste_percent.trim();
  if (fields.coats !== undefined) fields.coats = fields.coats.trim();
  let estimates;
  try {
    estimates = estimate(form.dataset.operation, fields);
  } catch (error) {
    if (!error.code) throw error;
    const field = form.elements.namedItem(error.field);
    errorText.dataset.code = error.code;
    errorText.textContent = error.message;
    if (field) {
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", "error guide");
      field.focus();
    }
    return;
  }
  promptText.hidden = true;
  heading.textContent = example ? "Example estimate" : "Your estimate";
  for (const [name, value, symbol] of estimates) {
    const term = document.createElement("dt");
    const amount = document.createElement("dd");
    term.textContent = labels[name];
    amount.dataset.result = name;
    const unit = symbol.replace("2", "²").replace("3", "³");
    amount.textContent = symbol === "1" ? value : value + " " + unit;
    rows.append(term, amount);
  }
  if (!example) panel.focus();
}

form.addEventListener("input", clearEstimate);
form.addEventListener("submit", event => {
  event.preventDefault();
  calculate();
});
form.querySelector("button[type=button]").addEventListener("click", () => {
  form.reset();
  calculate(true);
});
form.hidden = panel.hidden = false;
calculate(true);
