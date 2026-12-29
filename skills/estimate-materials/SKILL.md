---
name: estimate-materials
description: "Estimate concrete, finish and lumber quantities with OpenBuild when measured dimensions and package sizes are available."
---

# Prepare a material takeoff

Use at your own risk. Give estimates and information only. Remind users
to verify independently before ordering or building. No professional advice.
Fathers Contracting and contributors disclaim warranties and liability
to the extent permitted by law.

Use only non-identifying, authorized inputs. Exclude names, addresses,
keys, files and restricted text or tables. Use public links as locators only.
Never fetch, install, submit or decide design, compliance or approval.
Refer those decisions to the relevant authority or qualified professional.

1. Ask what is being measured and in which units. Which openings, waste
   percentage and supplier yields apply? Separate measured sizes from
   nominal labels. Hold a dependent order until packaging is known.
2. Choose the operation from the supplied geometry.
   - `slab` needs length, width and thickness. `footing` needs length,
     width and depth. For `cylinder` use height and either diameter or
     radius. For one shared pour send net `volumes` to `combined_pour`.
     Supply at most one of `purchase_step` or `bag_yield`, both volumes.
   - For `tile` or `flooring` use area and `pack_area`. For `drywall`
     use area and `sheet_area`. For `paint` use area, integer coats,
     area per litre (`coverage_per_litre`) and optional volume `can_size`.
     Supply opening areas once in `openings`. For `trim` use length
     and optional `piece_length`.
   - For `board_feet` use actual thickness, width and length for one board.
     For `cut_list` ask for `stock_length`, kerf and all pieces including
     repeats. Preserve exact losses and offcuts. No optimality claim.
3. For concrete and finishes confirm `waste_percent` (tool default 0).
   Show net, allowance, gross, whole purchase counts and purchased quantity
   separately. Use the tool's rounding once. Never choose structural sizes.

## Run locally

Use the installed OpenBuild CLI as below, passing JSON as one argument,
or call the same operation by name over local MCP with that object as
arguments. Read the JSON envelope or MCP `structuredContent`. Cite the
operation and provenance version with inputs, units, assumptions and warnings.
On error, preserve the reason and ask for corrections. Never bypass a refusal.
If tools are unavailable, stay read-only. Say what could not be checked,
list supplied facts and questions, and withhold unverified values and links.
Do no arithmetic yourself. These synthetic examples are never defaults.

```sh
openbuild slab --inputs '{"length":"20 ft","width":"12 ft","thickness":"4 in","waste_percent":10,"bag_yield":"25 L"}' --json
openbuild tile --inputs '{"area":"100 ft2","openings":["20 ft2"],"waste_percent":10,"pack_area":"20 ft2"}' --json
openbuild board_feet --inputs '{"thickness":"2 in","width":"6 in","length":"10 ft"}' --json
openbuild footing --inputs '{"length":"2 m","width":"50 cm"}' --json
```

Expect 100 bags (2.5 m³ purchased), five packs (100 ft²) and 10 bf.
The final negative example lacks depth. Ask for it with units before
estimating that footing. Never borrow the slab thickness.
