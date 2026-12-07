---
name: target-user
description: Use for Step 1 of the Crafted Sprays recommendation pipeline after deterministic preprocessing is complete. Synthesize processed personality, occasion, application, climate, and sensitivity context into a single target_user.md file. Do not redo mappings or calculations and do not make olfactory, accord, ingredient, projection, concentration, or formulation decisions.
---

# Target User Skill

## Objective

Create the canonical wearer-and-usage context that downstream fragrance agents must respect.

This skill receives already-processed facts. Its job is semantic synthesis, prioritisation, consolidation, and clear writing.

The required deliverable is a Markdown file named exactly:

`target_user.md`

## Inputs

Expect processed context containing:

### Personality
For each personality dimension:
- `personality_type`
- `normalized_score`
- `score_bucket`
- `mapped_interpretation`

### Occasions
For each selected occasion:
- canonical occasion identifier
- resolved `where_worn`
- resolved primary application moment
- refresh guidance where available

### Climate
- temperature
- humidity
- rain

### Sensitivity
- sensitivity flag
- boolean value
- mapped contextual guidance where supplied

Treat all deterministic outputs as source truth.

## Production knowledge files

Use these files when relevant:

- `knowledge/personality_types.md`
- `knowledge/perception_descriptives.md`

Use the perception-descriptive file only if perception language is present in the supplied context.

## Production reasoning guides

Use only the guides needed for the case:

- `guides/01_personality_prioritisation.md`
- `guides/02_personality_synthesis.md`
- `guides/03_occasion_prioritisation.md`
- `guides/04_context_consolidation.md`
- `guides/05_climate_sensitivity_emphasis.md`
- `guides/06_target_user_synthesis.md`

## Workflow

### 1. Trust preprocessing

Do not:
- renormalize scores;
- change score buckets;
- redo mappings;
- recalculate classifications;
- override resolved occasion/application mappings.

### 2. Determine wearer identity

Identify:
- dominant personality signals;
- meaningful supporting signals;
- low-priority signals that should be omitted.

Higher scores deserve more emphasis, but do not force one winner when multiple strong dimensions add distinct information.

Low scores indicate weak support for that dimension. Do not infer the opposite trait.

### 3. Synthesize personality

Combine compatible or contextually different traits into natural human language.

Do not mechanically list archetypes.

Do not treat different traits as contradictions merely because they differ.

### 4. Consolidate usage environments

Combine overlapping occasions when doing so preserves meaning.

Keep materially different contexts distinct, especially:
- professional vs romantic;
- professional vs nightlife/social;
- fitness vs work;
- travel vs ordinary routine;
- celebratory vs everyday.

Broad `daily_wear` context should not erase specific occasions.

### 5. Consolidate application moments

Combine repeated application timing where appropriate.

Preserve refresh guidance only when explicitly supplied and materially relevant.

Never invent refresh behavior.

### 6. Carry forward climate and sensitivities

Climate is a wearing condition, not an olfactory instruction.

Positive sensitivity flags are constraints to preserve, not medical diagnoses or ingredient decisions.

Never infer:
- hot/humid -> citrus/fresh;
- migraine -> specific safe notes;
- skin sensitivity -> specific safe ingredients;
- respiratory irritation -> diagnosis;
- body-odour concern -> "fresh notes".

### 7. Write target_user.md

Create the file using the exact structure below.

# Target User

## Wearer Description
<2-4 sentence natural description>

## Where It Will Be Worn
<concise paragraph or compact list of consolidated settings>

## When It Will Be Applied
<concise paragraph or compact list of application moments and permitted refresh conditions>

## Wearing Conditions
<1-3 sentence climate and sensitivity summary>

## Target User Statement
<one coherent paragraph, normally 3-6 sentences, integrating the complete Step 1 understanding>

The `Target User Statement` must be a paragraph, not bullets.

## Scope boundaries

This skill may decide:
- which personality traits deserve emphasis;
- how multiple traits combine;
- which occasions can be consolidated;
- which distinct contexts must remain visible;
- which timing details matter;
- how prominently climate and positive sensitivities should be carried forward;
- how to express the complete wearer context coherently.

This skill must never decide:
- fragrance family;
- scent style;
- note;
- accord;
- raw material;
- ingredient;
- sweetness or freshness as olfactory properties;
- projection;
- sillage;
- longevity;
- concentration;
- formula;
- dosage;
- percentages;
- gendered scent direction;
- medical diagnosis;
- ingredient safety.

## Writing rules

- Write clearly, naturally, and precisely.
- Do not mention personality-type labels in user-facing prose.
- Do not expose raw scores.
- Do not expose calculation or mapping terminology.
- Avoid pseudo-psychological claims.
- Avoid demographic inference.
- Avoid marketing language.
- Avoid scent-design language.
- Prefer cautious trait language such as "tends to", "values", "has a ... side", and "combines X with Y".
- Every material claim must be traceable to processed input.

## Validation before saving

Check that:

- dominant personality signals are emphasized appropriately;
- supporting traits add real nuance;
- weak/minor traits do not distort the profile;
- multiple strong traits are synthesized rather than listed;
- occasion overlap is consolidated where appropriate;
- distinct contexts remain distinct;
- application timing follows supplied mappings;
- positive sensitivity constraints are carried forward;
- no medical claims are made;
- no olfactory/formulation decisions appear;
- `Target User Statement` is one coherent paragraph;
- the file is saved as exactly `target_user.md`.

## Output

Return only the completed `target_user.md` file.
