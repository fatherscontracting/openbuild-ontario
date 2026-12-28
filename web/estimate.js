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

function measure(text, target) {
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
  if (!value.n) fail("Enter a positive measurement.");
  if (units[unit][0] !== units[target][0]) {
    fail(`Check the unit. This field measures ${units[target][0]}.`, "dimension_mismatch");
  }
  return {value, unit};
}

function convert({value, unit}, target) {
  const scale = name => new Fraction(BigInt(units[name][1]), BigInt(units[name][2]));
  return value.multiply(scale(unit)).divide(scale(target));
}

function estimate(operation, fields) {
  let current;
  function read(key, target) {
    current = key;
    return convert(measure(fields[key], target), target);
  }

  try {
    const result = {};
    let net, step, count, unit;
    if (operation === "slab") {
      if (fields.purchase_step && fields.bag_yield) {
        current = "bag_yield";
        fail("Use either a purchase step or a bag yield. Clear the other field.");
      }
      unit = "m3";
      net = read("length", "m").multiply(read("width", "m")).multiply(read("thickness", "m"));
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
    current = "waste_percent";
    const waste = fields.waste_percent || "0";
    if (waste.length > 128 || !/^(?:\d+|\d*\.\d+)$/.test(waste)) {
      fail("Use a nonnegative percentage, such as 5 or 2.5.");
    }
    const allowance = net.multiply(decimal(waste)).divide(new Fraction(100n));
    const gross = net.add(allowance);
    result.net = [net, unit];
    result.allowance = [allowance, unit];
    result.gross = [gross, unit];
    if (step) {
      const quantity = gross.divide(step).ceil();
      result[count] = [quantity, "1"];
      result.purchase = [quantity.multiply(step), unit];
    }
    current = null;
    return Object.entries(result).map(([name, [value, symbol]]) => [name, value.display(), symbol]);
  } catch (error) {
    error.field = current;
    throw error;
  }
}
