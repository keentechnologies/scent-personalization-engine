---
name: final-proportion
description: Use after accord_selection.md is complete for all three directions. Convert each selected three-accord structure into an exact 10.00 ml accord blend, preserve the selected accord roles, generate the checkout recommendation metadata required by Crafted Sprays, and return exactly one final_recommendations.json object containing request_id and three ranked recommendations. Do not change accord identities or primary roles and do not formulate outside the three selected accords.
---

# Final Proportion Skill

## Objective

Turn the three completed accord selections into three production starting formulas and checkout recommendation objects.

For each recommendation:

- use exactly the three accords selected upstream;
- preserve each accord's primary role;
- assign a 10.00 ml starting proportion across the three accords;
- generate the checkout-facing metadata;
- return structured JSON only.

The required output artifact is:

`final_recommendations.json`

---

# Required inputs

Read:

1. `accord_selection.md`
2. `request_id`
3. the Accord Briefs for the three selected accords in each direction

Optional upstream data may include:
- explicit recommendation ranking;
- precomputed match scores;
- exact visual-family mapping;
- additional checkout metadata.

If `accord_selection.md` is missing or contains an `UNRESOLVED` slot, do not create a production formula for that direction.

---

# Immutable upstream truth

Do not:

- replace a selected accord;
- add a fourth accord;
- remove an accord;
- change a primary role;
- reinterpret the Olfactory Direction;
- invent an accord outside the selection;
- change the selected direction name merely for convenience.

The Final Proportion skill decides **relative amount**, not identity.

---

# Exact formulation rule

For every valid recommendation:

```text
accord_1_ml + accord_2_ml + accord_3_ml = 10.00
```

Exactly.

All `accord_*_ml` values are in millilitres of the **accord mixture only**.

This 10 ml object is not the final perfume bottle formula and does not include ethanol, fixative, stabilizer, water, or any other material.

---

# Professional proportioning principle

Primary role does not map to a fixed percentage.

Never use a universal rule such as:

```text
Core = 50%
Support = 30%
Modifier = 20%
```

Instead determine starting proportions from the interaction of:

- primary role;
- secondary functions;
- accord character;
- relative intensity;
- diffusion;
- persistence/substantivity;
- texture;
- structural tendency;
- takeover risk;
- redundancy risk;
- intended attention level;
- intended development;
- direction fidelity;
- explicit watch-outs from Accord Selection.

The proportion is a **professional starting hypothesis** for trial and evaluation.

It is not a guarantee of final sensory balance.

---

# Core dominance

Every recommendation contains exactly one Core accord.

The Core must remain the central identity of the finished 10 ml accord blend.

However:

> central identity does not require the Core to have the largest physical volume.

A highly intense or diffusive Core may require less volume than a softer Support while still remaining perceptually dominant.

Therefore distinguish:

- **physical proportion**
- **perceptual dominance**

The goal is perceptual role fidelity.

---

# Reasoning workflow

For each of the three directions:

## Step 1 — Read the complete Accord Selection handoff

Extract:

- selected accords;
- primary roles;
- secondary functions;
- selection rationale;
- Must Contribute;
- Must Not Do;
- interaction logic;
- Composition Logic;
- Direction Fidelity;
- compromises/gaps;
- Handoff to Proportion Agent:
  - Must Preserve
  - Flexible
  - Watch-outs

Do not assign numbers yet.

## Step 2 — Read the three Accord Briefs

For each selected accord collect only supported information about:

- overall character;
- structural tendency;
- texture;
- intensity/presence;
- development;
- diffusion;
- persistence;
- functional strengths;
- role suitability;
- risks/watch-outs.

If a critical property is UNKNOWN, explicitly reduce confidence and avoid inventing it.

## Step 3 — Set the Core dominance target

Determine how strongly the Core must dominate perceptually:

- `clear_core`
- `moderate_core`
- `shared_character`

`shared_character` still requires one identifiable Core; it simply allows stronger non-Core expression.

Use the upstream direction, role architecture, and interaction logic.

## Step 4 — Estimate relative accord power

For each accord assign an internal qualitative power class using only verified/supplied information:

- `low`
- `low_moderate`
- `moderate`
- `moderate_high`
- `high`
- `unknown`

Power considers:
- intensity;
- diffusion;
- recognisability;
- density;
- persistence;
- takeover risk.

This is an internal reasoning aid and does not need to appear in checkout JSON.

Do not fabricate a class from the accord name.

## Step 5 — Establish an initial role balance

Start from role relationships, not fixed percentages.

### Core
Needs enough representation to preserve central identity.

### Support
May range from quiet reinforcement to substantial body-building.

### Modifier
Use only enough to change treatment to the required degree.

### Contrast
Use enough to create perceivable tension without replacing the Core.

### Bridge
Use enough to make the transition/function work; avoid unnecessary prominence.

Secondary functions modify the starting balance.

Examples:

- `lift` may need sufficient opening presence even if total volume is modest.
- `anchor` may justify more or less volume depending on strength/persistence.
- `softening` should be sufficient to round the structure but not blur it.
- `signature` should be recognizable but not become the Core.
- `counterbalance` should correct excess rather than create a new theme.
- `drydown_continuity` must remain detectable late enough to preserve identity.

## Step 6 — Adjust for relative power

If an accord is much stronger than its partners:
- reduce its physical proportion before sacrificing role fidelity.

If an accord is much softer:
- it may require a larger physical proportion to perform its assigned role.

Never equate volume with importance.

## Step 7 — Adjust for development

Use available structural/development data to prevent:

- top-heavy collapse;
- hollow heart;
- generic drydown;
- base takeover;
- opening that contradicts the direction.

The complete 10 ml blend should plausibly preserve the intended development from the original direction.

## Step 8 — Adjust for texture and attention

Check whether the tentative balance preserves:

- desired texture;
- desired noticeability;
- direction's emotional/social character.

Do not use formula quantity to make medical-safety claims.

## Step 9 — Check role integrity

Ask:

- Can the Core still be recognized as the central identity?
- Is Support actually supporting?
- Is Modifier changing treatment without taking over?
- Is Contrast creating tension rather than conflict?
- Is Bridge connecting rather than becoming a theme?

Revise ratios if not.

## Step 10 — Normalize to exactly 10.00 ml

Convert the relative balance into millilitres.

Rules:

- exactly three numeric values;
- each value > 0;
- round to 0.01 ml;
- final sum must equal exactly 10.00 ml;
- if rounding creates a remainder, assign the correction to the accord whose role can absorb the smallest relative change without violating role fidelity.

Do not output hidden precision.

## Step 11 — Generate checkout metadata

For each direction generate:

- `id`
- `rank`
- `match_score`
- `name`
- `short_description`
- `fragrance_family`
- `visual_family_id`
- `personality_tags`

Use the rules in:
- `knowledge/checkout_output_contract.md`
- `knowledge/visual_family_ids.md`
- `knowledge/personality_tags.md`

## Step 12 — Final validation

Validate:
- three recommendations;
- exact 10.00 ml total each;
- exact upstream accord names;
- exact upstream primary roles;
- valid checkout enums;
- no extra accord;
- no bottle-level formulation;
- no safety claim.

---

# Ranking and match-score rule

If the orchestrator supplies ranking, preserve it.

Otherwise use upstream direction order as checkout display order:

- Direction 1 → rank 1
- Direction 2 → rank 2
- Direction 3 → rank 3

This is a display-order fallback, not scientific confidence.

If `match_score` is supplied by deterministic backend code, preserve it.

Otherwise generate an integer within the checkout bands:

- rank 1: 90–95
- rank 2: 85–90
- rank 3: 80–85

Do not claim the match score is an experimentally measured probability.

---

# Checkout-name generation

`name` must:

- be concise;
- sound like a fragrance concept;
- be based on the selected accords and final direction;
- not expose internal role terminology;
- not contain percentages or ml.

`short_description` must:

- be one concise sentence;
- explain the fragrance impression in normal customer-facing language;
- remain faithful to the actual selected accords/direction;
- avoid unsupported performance or safety claims.

---

# Fragrance family generation

Generate a concise customer-facing `fragrance_family` from the actual three-accord structure.

Do not simply concatenate all accord names.

Then map it to exactly one allowed `visual_family_id`.

If no approved mapping is defensible, use the closest allowed visual family only when semantic fit is clear; otherwise fail validation rather than inventing an ID.

---

# Personality tags

Return exactly 3 unique tags from the approved enum.

Choose tags based on:

- upstream emotional intent/direction;
- selected accord semantics;
- final proportional balance.

Do not invent new personality tags.

---

# Required JSON output

Return exactly:

```json
{
  "request_id": "<request id>",
  "recommendations": [
    {
      "id": "rec_01",
      "rank": 1,

      "accord_1_nm": "<exact accord name>",
      "accord_1_role": "<exact primary role>",
      "accord_1_ml": 0.00,

      "accord_2_nm": "<exact accord name>",
      "accord_2_role": "<exact primary role>",
      "accord_2_ml": 0.00,

      "accord_3_nm": "<exact accord name>",
      "accord_3_role": "<exact primary role>",
      "accord_3_ml": 0.00,

      "total_accord_ml": 10.00,

      "match_score": 0,
      "name": "<checkout name>",
      "short_description": "<checkout description>",
      "fragrance_family": "<customer-facing family>",
      "visual_family_id": "<approved enum>",
      "personality_tags": [
        "<approved tag>",
        "<approved tag>",
        "<approved tag>"
      ]
    },
    {
      "id": "rec_02",
      "rank": 2
    },
    {
      "id": "rec_03",
      "rank": 3
    }
  ]
}
```

The abbreviated rec_02 and rec_03 above indicate the same complete schema. Production output must include every required field for all three.

---

# Output constraints

- valid JSON only;
- no Markdown fences;
- no commentary outside JSON;
- exactly one top-level `request_id`;
- exactly three recommendations;
- recommendation IDs exactly `rec_01`, `rec_02`, `rec_03`;
- ranks exactly 1, 2, 3;
- exactly three accords per recommendation;
- `total_accord_ml` exactly `10.00`;
- exactly three unique approved personality tags;
- `visual_family_id` must be an approved value.

---

# Scope boundaries

This skill may decide:

- relative proportion of the three already-selected accords;
- checkout name;
- short description;
- customer-facing fragrance family;
- allowed visual family;
- allowed personality tags;
- fallback display rank;
- fallback match-score integer within approved band.

This skill must never decide:

- different accords;
- new primary roles;
- raw-material formula inside an accord;
- ethanol amount;
- DPG/fixative amount;
- stabilizer amount;
- final bottle concentration;
- final 50 ml or 100 ml formula;
- IFRA compliance;
- medical safety;
- guaranteed longevity/projection.

---

# Failure behavior

If any direction contains `UNRESOLVED`:
- do not invent a substitute;
- return an error object for that recommendation in orchestration implementations that support partial failure;
- otherwise fail the full skill clearly before checkout.

If `request_id` is missing:
- fail rather than inventing one.

If an exact selected accord name or role cannot be recovered:
- fail rather than guessing.

If exact 10.00 ml normalization fails:
- correct arithmetic before returning output.

## Output

Return only the valid final JSON object.
