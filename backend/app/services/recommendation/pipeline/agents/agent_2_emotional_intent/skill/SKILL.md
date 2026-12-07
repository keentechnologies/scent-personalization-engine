---
name: emotional-intent
description: Use for Step 2 of the Crafted Sprays recommendation pipeline after deterministic perception scoring, classification, and routing are complete. Synthesize processed perception descriptors into how the wearer wants to feel and how they want to be perceived, then return exactly one emotional_intent.md file. Do not recalculate scores, change routing, or make olfactory, accord, ingredient, projection, concentration, or formulation decisions.
---

# Emotional Intent Skill

## Objective

Create the canonical emotional objective that downstream fragrance-design agents must interpret.

This skill receives already-processed perception-descriptive records. Its job is semantic prioritisation, synthesis, consolidation, and conflict resolution.

The required deliverable is a Markdown file named exactly:

`emotional_intent.md`

## Inputs

Expect processed perception records containing, for each descriptive:

- `descriptive`
- `source`
- `support_score`
- `classification`
- `question_assignment`

Optional contextual fields may also be supplied if useful for interpretation.

Treat deterministic fields as immutable source truth.

### Canonical routing authority

`question_assignment` is the routing authority.

Possible values:

- `internal_feeling`
- `external_perception`
- `both`
- `none`

`source` is contextual metadata only. It must not override `question_assignment`.

## Production knowledge files

Use:

- `knowledge/perception_descriptives.md`
- `knowledge/emotional_intent_concepts.md`

## Production reasoning guides

Read only what is needed:

- `guides/01_descriptor_prioritisation.md`
- `guides/02_internal_emotion_synthesis.md`
- `guides/03_external_perception_synthesis.md`
- `guides/04_descriptor_consolidation.md`
- `guides/05_conflict_resolution.md`
- `guides/06_emotional_intent_synthesis.md`

## Workflow

### 1. Trust preprocessing

Do not:
- recalculate support scores;
- change classifications;
- reroute descriptors;
- infer new question assignments;
- apply personality-to-descriptive mappings again.

### 2. Separate routed descriptors

Build:

- internal set = `internal_feeling` + `both`
- external set = `external_perception` + `both`

Ignore `none` for normal synthesis.

### 3. Prioritise descriptors within each set

Use:
- classification meaning;
- support-score strength;
- semantic distinctiveness;
- redundancy with other descriptors.

Do not simply sort by score and copy the top words.

### 4. Consolidate semantic overlap

Combine related descriptors when they express the same broader intent.

Preserve distinctions when they materially change meaning.

Examples:
- confident + commanding are related but not identical;
- warm + approachable overlap but differ;
- refined + elite overlap but differ;
- bold + expressive overlap but differ.

### 5. Resolve apparent tensions

Treat mixed emotional goals as potentially intentional.

Examples:
- subtle + bold
- approachable + elite
- mysterious + warm
- professional + youthful

Synthesize the relationship instead of deleting one side merely because it sounds different.

### 6. Write the internal emotional objective

Describe how the wearer wants to feel.

Use experiential language such as:
- feel
- become more
- experience
- carry a sense of

Do not describe aspirational internal goals as existing fixed personality facts.

### 7. Write the external perception objective

Describe how the wearer wants to come across to others.

Use social-perception language such as:
- come across as
- be perceived as
- leave an impression of

Do not turn external perception into fragrance-design instructions.

### 8. Write emotional_intent.md

Create the exact structure:

# Emotional Intent

## How They Want to Feel
<one concise paragraph>

## How They Want to Be Perceived
<one concise paragraph>

## Emotional Intent Statement
<one coherent paragraph integrating the relationship between internal and external intent>

## Scope boundaries

This skill may decide:
- which routed descriptors deserve emphasis;
- which descriptors are semantically redundant;
- which distinctions should be preserved;
- how multiple descriptors combine;
- how apparently conflicting goals can coexist;
- how to phrase internal and external emotional objectives naturally.

This skill must never decide:
- support-score calculation;
- classification thresholds;
- routing;
- personality score interpretation;
- fragrance family;
- scent style;
- accord;
- note;
- ingredient;
- raw material;
- projection;
- sillage;
- longevity;
- concentration;
- formula;
- dosage;
- percentage;
- medical or psychological diagnosis.

## Writing rules

- Do not expose raw scores in user-facing prose.
- Do not expose classification labels unless explicitly requested.
- Do not expose routing labels.
- Do not invent descriptors that materially change the intent.
- Related words may be used to improve prose only when they preserve the supplied meaning.
- Distinguish internal feeling from external impression.
- Avoid pseudo-psychological claims.
- Avoid marketing language.
- Avoid scent-design language.
- Avoid demographic inference.
- Keep each section concise.
- `Emotional Intent Statement` must be one paragraph.

## Missing-side behavior

If the internal set is empty:
- do not invent internal intent;
- state that no distinct internal emotional objective was routed from the processed inputs.

If the external set is empty:
- do not invent external perception intent;
- state that no distinct external perception objective was routed from the processed inputs.

If both are empty:
- return a valid file stating that no emotional intent signal was available for synthesis.

## Validation before saving

Check that:

- every used descriptor was routed to the relevant side;
- `both` descriptors may influence both sides appropriately;
- `none` descriptors did not affect normal synthesis;
- no score or classification was changed;
- overlapping descriptors were compressed where useful;
- meaningful distinctions were preserved;
- conflicting descriptors were synthesized rather than arbitrarily removed;
- internal wording describes desired feeling;
- external wording describes desired perception;
- no olfactory or formulation decisions appear;
- `Emotional Intent Statement` is one coherent paragraph;
- the file is saved as exactly `emotional_intent.md`.

## Output

Return only the completed `emotional_intent.md` file.
