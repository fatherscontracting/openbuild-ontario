"use strict";

// Formula v1. Keep exact ratios through all conversions and purchase rounding.
class Fraction {
  constructor(n, d = 1n) {
    let a = n < 0n ? -n : n;
    let b = d;
    while (b) [a, b] = [b, a % b];
    this.n = n / a;
    this.d = d / a;
  }

  add(x) { return new Fraction(this.n * x.d + x.n * this.d, this.d * x.d); }
  subtract(x) { return this.add(new Fraction(-x.n, x.d)); }
  multiply(x) { return new Fraction(this.n * x.n, this.d * x.d); }
  divide(x) { return new Fraction(this.n * x.d, this.d * x.n); }
  ceil() { return new Fraction((this.n + this.d - 1n) / this.d); }

  // Display integers exactly. Round positive nonintegers once to binary64,
  // including when the numerator or denominator alone would overflow.
  display() {
    if (this.d === 1n) return String(this.n);
    let exponent = this.n.toString(2).length - this.d.toString(2).length;
    // Compare floor(n / 2^exponent) with the integer denominator.
    if ((this.n << BigInt(-exponent)) < this.d) exponent--;
    const shift = Math.min(1074, 52 - exponent);
    const n = this.n << BigInt(Math.max(0, shift));
    const d = this.d << BigInt(Math.max(0, -shift));
    let q = n / d;
    const twice = 2n * (n % d);
    if (twice > d || (twice === d && q % 2n)) q++;
    const value = Number(q) * 2 ** -shift;
    if (!Number.isFinite(value) || !value) fail("Use quantities within numeric range.");
    // Above the safe integer range, plain digits can look like a different
    // exact integer when read back. Reserve those for the integer branch.
    return value > Number.MAX_SAFE_INTEGER ? value.toExponential() : String(value);
  }
}

function fail(message, code = "invalid_inputs") {
  throw Object.assign(new Error(message), {code});
}

function decimal(text) {
  const [whole, part = ""] = text.split(".");
  return new Fraction(BigInt(whole + part), 10n ** BigInt(part.length));
}

function amount(text) {
  if (!text.includes("/")) return decimal(text);
  const parts = text.split(/[ \t]+|\//).map(BigInt);
  const d = parts.pop(), n = parts.pop();
  if (!d || (parts.length && n >= d)) fail("Check the fraction and its denominator.");
  return new Fraction((parts[0] || 0n) * d + n, d);
}

const numberPattern = String.raw`(\d+(?:[ \t]+\d+)?/\d+|\d*\.\d+|\d+)`;
const compound = new RegExp(String.raw`^(\d+)[ \t]*(?:ft|'|′)[ \t]*${numberPattern}[ \t]*(?:in|"|″)$`);
const single = new RegExp(String.raw`^${numberPattern}[ \t]*([^\s0-9]\S*)$`);

function measure(text, target, allowZero = false) {
  if (text.length > 128) fail("Use at most 128 characters per measurement.");
  const input = text.trim();
  const feet = input.match(compound);
  let value, unit;
  if (feet) {
    const inches = amount(feet[2]);
    if (inches.n >= 12n * inches.d) fail("Use fewer than 12 inches after feet.");
    value = new Fraction(12n * BigInt(feet[1])).add(inches);
    unit = "in";
  } else {
    const match = input.match(single);
    if (!match) fail("Enter an unsigned measurement including its unit.");
    value = amount(match[1]);
    unit = match[2].replaceAll("²", "2").replaceAll("³", "3")
      .replace(/^['′]$/, "ft").replace(/^["″]$/, "in");
  }
  if (!Object.hasOwn(units, unit)) fail("Check the unit and its capitalization.");
  if (!allowZero && !value.n) fail("Enter a positive measurement.");
  if (units[unit][0] !== units[target][0]) {
    fail(`Check the unit. This field measures ${units[target][0]}.`, "dimension_mismatch");
  }
  return {value, unit};
}

function convert({value, unit}, target) {
  const scale = name => new Fraction(BigInt(units[name][1]), BigInt(units[name][2]));
  return value.multiply(scale(unit)).divide(scale(target));
}

const hundred = new Fraction(100n);

function wasteRate(text) {
  const waste = text.trim() || "0";
  if (waste.length > 128 || !/^(?:\d+|\d*\.\d+)$/.test(waste)) {
    fail("Use a nonnegative percentage, such as 5 or 2.5.");
  }
  return decimal(waste);
}

function order(net, unit, waste, step, count) {
  const allowance = net.multiply(waste).divide(hundred);
  const gross = net.add(allowance);
  const result = {net: [net, unit], allowance: [allowance, unit], gross: [gross, unit]};
  if (step) {
    const quantity = gross.divide(step).ceil();
    result[count] = [quantity, "1"];
    result.purchase = [quantity.multiply(step), unit];
  }
  return result;
}

// Round a nonnegative ratio half up without converting money or rates to floats.
function fixed(value, places) {
  const scaled = value.n * 10n ** BigInt(places);
  const digits = String((2n * scaled + value.d) / (2n * value.d)).padStart(places + 1, "0");
  return digits.slice(0, -places) + "." + digits.slice(-places);
}

function pricing(fields, get) {
  const currency = get("currency");
  if (!/^[A-Z]{3}$/.test(currency)) fail("Enter three uppercase letters.");
  const amount = get("cost");
  if (!/^\d{1,16}(?:\.\d{1,2})?$/.test(amount) || !decimal(amount).n) {
    fail("Enter positive cost with up to 16 whole digits and two decimal places.");
  }
  const cost = decimal(amount);
  const markup = Boolean(fields.markup_percent);
  const rate = get(markup ? "markup_percent" : "margin_percent");
  if (markup === Boolean(fields.margin_percent)) fail("Enter either markup or margin, never both.");
  if (!/^\d{1,16}(?:\.\d{1,6})?$/.test(rate)) {
    fail("Enter a nonnegative rate with up to 16 whole digits and six decimal places.");
  }
  const percent = decimal(rate);
  if (!markup && percent.n >= 100n * percent.d) fail("Margin must be below 100%.");
  const price = markup ? cost.multiply(hundred.add(percent)).divide(hundred)
                       : cost.multiply(hundred).divide(hundred.subtract(percent));
  const profit = price.subtract(cost);
  const margin = fixed(profit.multiply(hundred).divide(price), 6);
  if (margin === "100.000000") fail("Reduce markup. Margin rounds to 100%.");
  const selling = fixed(price, 2);
  return {
    cost: [fixed(cost, 2), currency],
    markup_percent: [fixed(profit.multiply(hundred).divide(cost), 6), "%"],
    margin_percent: [margin, "%"],
    profit: [fixed(decimal(selling).subtract(cost), 2), currency],
    price: [selling, currency],
  };
}

function slopeMultiplier(slope) {
  // A rational slope in lowest terms has an exact multiplier iff the
  // hypotenuse of its integer triangle is an integer. Use Newton iteration.
  const square = slope.n ** 2n + slope.d ** 2n;
  let root = 1n << BigInt(Math.ceil(square.toString(2).length / 2));
  while (true) {
    const next = (root + square / root) / 2n;
    if (next >= root) break;
    root = next;
  }
  if (root * root === square) return new Fraction(root, slope.d);
  // Like roofing.py, preserve the binary64 hypot value as a ratio for the
  // final multiplication. Multipliers are >= 1, so 52 bits cover the fraction.
  const factor = Math.hypot(1, Number(slope.display()));
  return new Fraction(BigInt(factor * 2 ** 52), 2n ** 52n);
}

function estimate(operation, fields) {
  let current;
  function get(key) {
    current = key;
    return fields[key];
  }
  function read(key, target, allowZero = false) {
    return convert(measure(get(key), target, allowZero), target);
  }

  try {
    const result = {};
    let net, step, count, unit;
    if (operation === "markup_margin") return pricing(fields, get);
    if (operation === "board_feet") {
      const volume = read("thickness", "in").multiply(read("width", "in")).multiply(read("length", "in"));
      return {board_feet: [convert({value: volume, unit: "in3"}, "bf"), "bf"]};
    }
    if (operation === "roof_area") {
      const projection = measure(get("projection"), "m2");
      unit = projection.unit;
      let area = projection.value;
      if (fields.overhang) area = area.add(read("overhang", unit, true));
      const factor = slopeMultiplier(read("rise", "m", true).divide(read("run", "m")));
      return {
        horizontal_area: [area, unit], slope_multiplier: [factor, "1"],
        roof_area: [area.multiply(factor), unit],
      };
    }
    if (operation === "trim") {
      const length = measure(get("length"), "m");
      unit = length.unit;
      net = length.value;
      if (fields.piece_length) step = read("piece_length", unit);
      count = "pieces";
    } else if (operation === "slab" || operation === "cylinder") {
      if (fields.purchase_step && fields.bag_yield) {
        current = "bag_yield";
        fail("Use either a purchase step or a bag yield. Clear the other field.");
      }
      unit = "m3";
      if (operation === "cylinder") {
        if (Boolean(fields.radius) === Boolean(fields.diameter)) {
          current = "radius";
          fail("Enter exactly one of radius or diameter.");
        }
        const radius = fields.radius ? read("radius", "m") : read("diameter", "m").divide(new Fraction(2n));
        const pi = decimal("3.141592653589793238462643383279502884");
        net = pi.multiply(radius).multiply(radius).multiply(read("height", "m"));
      } else {
        net = read("length", "m").multiply(read("width", "m")).multiply(read("thickness", "m"));
      }
      result.net_ft3 = [convert({value: net, unit}, "ft3"), "ft3"];
      if (fields.purchase_step) {
        step = read("purchase_step", unit);
        count = "increments";
      } else if (fields.bag_yield) {
        step = read("bag_yield", unit);
        count = "bags";
      }
    } else {
      current = "area";
      const area = measure(fields.area, "m2");
      unit = area.unit;
      net = area.value;
      if (fields.openings) {
        current = "openings";
        const openings = fields.openings.split(",", 101);
        if (openings.length > 100) fail("Enter up to 100 openings.");
        for (const opening of openings) {
          net = net.subtract(convert(measure(opening, unit), unit));
        }
        if (net.n < 0n) fail("Openings exceed the total area.");
      }
      if (operation === "paint") {
        current = "coats";
        if (!/^\d{1,128}$/.test(fields.coats) || !BigInt(fields.coats)) {
          fail("Enter a positive whole number of coats.");
        }
        result.net_area = [net, unit];
        const coats = new Fraction(BigInt(fields.coats));
        net = net.multiply(coats).divide(read("coverage_per_litre", unit));
        unit = "L";
        if (fields.can_size) step = read("can_size", unit);
        count = "cans";
      } else {
        const sheets = operation === "drywall";
        step = read(sheets ? "sheet_area" : "pack_area", unit);
        count = sheets ? "sheets" : "packs";
      }
    }
    return {...result, ...order(net, unit, wasteRate(get("waste_percent")), step, count)};
  } catch (error) {
    error.field = current;
    throw error;
  }
}
