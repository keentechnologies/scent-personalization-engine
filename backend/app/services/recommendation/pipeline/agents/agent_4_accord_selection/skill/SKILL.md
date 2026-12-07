---
name: accord-selection
description: Use after olfactory_directions.md has been created and a shortlisted accord pool is available. For each of the three directions, first derive the ideal three-accord role architecture from the exact Olfactory Direction fields, then select exactly one shortlisted accord as Core and exactly two additional shortlisted accords for the remaining required roles. Save exactly one accord_selection.md file. Never invent accords outside the shortlist and never decide formula percentages or proportions.
---

# Accord Selection

## Objective

Convert each of the three conceptual directions in `olfactory_directions.md` into the best possible three-accord structure using only the supplied shortlisted accords.

The reasoning order is mandatory:

1. read the direction;
2. determine the ideal accord roles;
3. define what each role must accomplish;
4. search the shortlist for the best accord for each role;
5. validate the selected three-accord system.

Do not pick accords first and assign roles afterward.

## Accord Knowledge Base

Before selecting any accord, read:

- `knowledge/accord_brief_manifest.md`
- the individual brief file for each accord present in the runtime shortlist
- `guides/09_use_accord_briefs.md`

The Accord Brief is the semantic bridge between the conceptual Olfactory Direction and actual accord selection.

Do not select an accord from its name alone.

If an accord brief does not contain enough verified information to judge the required role, treat that accord as insufficiently characterised rather than inventing missing properties.

## Required Inputs

Read:

1. `olfactory_directions.md`
2. the supplied shortlisted accord pool

If either is missing or empty, stop and report the problem.

## Exact Olfactory Direction input contract

`olfactory_directions.md` contains exactly three sections:

- `Direction 1`
- `Direction 2`
- `Direction 3`

Each direction contains these exact fields:

### Main Idea
What the direction prioritises and how it answers the brief.

### Overall Feel
How the fragrance should feel as a whole.

### How It Should Make the Wearer Feel
The intended internal emotional effect.

### How Other People Should See the Wearer
The intended external impression.

### Texture
The desired perceptual texture, such as light, smooth, sharp, soft, clear, full, layered, etc., explained in normal language.

### Attention Level and Development
How noticeable the fragrance should be and how its character should evolve over time.

### Why It Fits
How the direction connects to wearer, emotional intent, use settings, climate, and sensitivities.

### What to Avoid
Explicit failures that must not appear in the selected accord structure.

The final file also contains:

### Why These Three Are Different
Use this only as cross-direction context. Do not turn it into another direction.

Do not expect or require upstream fields such as:
- fragrance family;
- notes;
- ingredients;
- accords;
- opening accord;
- heart accord;
- drydown accord;
- raw materials.

The Olfactory Direction skill intentionally does not choose those.

## Locked composition rule

For each direction select exactly 3 accord slots.

Exactly 1 must have primary role:

- `core`

Exactly 2 additional accords must fill direction-specific roles chosen from:

- `support`
- `modifier`
- `contrast`
- `bridge`

Repeated non-core roles are allowed only when they perform materially different jobs and the distinction is explicitly justified.

## Secondary functional tags

A selected accord may additionally perform:

- `lift`
- `heart_expansion`
- `anchor`
- `texture`
- `diffusion`
- `softening`
- `signature`
- `counterbalance`
- `drydown_continuity`

These are secondary functions, not substitutes for the primary role.

## Workflow

### Step 1 — Read the complete direction

Read all eight fields together.

Do not reduce the direction to one adjective.

Extract:

- the central identity the fragrance must communicate;
- the internal emotional effect;
- the external impression;
- the desired texture;
- the attention level;
- the intended development over time;
- use/climate/sensitivity constraints from `Why It Fits`;
- all explicit failures from `What to Avoid`.

### Step 2 — Translate the conceptual direction into functional needs

Before looking at accord names, ask:

1. What accord character must define this direction?
2. What would be missing if only that central character existed?
3. What must be changed, reinforced, contrasted, or connected?
4. What must the structure do over time?
5. What texture must be created?
6. What attention level must be supported?
7. What must be avoided?

### Step 3 — Define the Core requirement

Every direction needs exactly one Core.

Write a plain-language requirement such as:

"The Core must create a restrained, polished central identity that feels composed and quietly confident rather than forceful."

Do not name an accord yet.

### Step 4 — Define the other two ideal roles

Choose the two most important additional compositional jobs.

Use:

- `support` when the Core needs reinforcement, fullness, extension, or structural completion;
- `modifier` when the Core's treatment needs to change;
- `contrast` when deliberate tension is needed;
- `bridge` when required qualities or stages would otherwise feel disconnected.

Then define the required function for each role.

Example:

Role 2 — Support:
"Add enough lift and openness to prevent the Core from feeling static."

Role 3 — Modifier:
"Make the result smoother and more approachable without weakening its composure."

### Step 5 — Search only the shortlisted accords

Now evaluate the shortlist.

For each role, read the individual Accord Brief for every eligible shortlisted candidate.

Compare candidates using only verified or approved information from those briefs and the supplied runtime metadata:

- family/character;
- facets;
- top/heart/base tendency;
- texture;
- intensity;
- diffusion;
- persistence;
- emotional character;
- compatibility;
- strengths;
- limitations;
- restrictions.

Do not invent metadata that was not supplied.

### Step 6 — Select exactly one Core

The Core is the accord that best represents the central identity described across:

- Main Idea;
- Overall Feel;
- internal effect;
- external impression;
- Texture;
- Attention Level and Development.

The Core is not automatically the heaviest, longest-lasting, or base-oriented accord.

### Step 7 — Select the two non-Core accords

Select the shortlisted accord that best performs each previously defined role.

The accord must be chosen because it solves the role requirement, not merely because it smells compatible.

### Step 8 — Assign secondary functions

Assign only functions that the selected accord genuinely performs in this direction.

### Step 9 — Validate against the exact direction

Check the selected three accords against every original field:

- Does the system preserve the Main Idea?
- Does it create the Overall Feel?
- Can it plausibly support the internal emotional effect?
- Can it plausibly support the desired external impression?
- Does it match the Texture?
- Does it support the Attention Level and Development?
- Does it respect the use/climate/sensitivity context in Why It Fits?
- Does it avoid every item in What to Avoid?

### Step 10 — Validate the three-accord system

Check:

- exactly one Core;
- exactly three accord slots;
- no unnecessary redundancy;
- no non-Core accord takes over the central identity;
- no serious incompatibility is ignored;
- the three accords collectively cover the most important functions;
- every resolved accord exists in the supplied shortlist.

Do not add a fourth accord to solve a problem.

### Step 11 — Handle shortlist gaps

If no shortlisted accord can adequately fill a required role:

- use `UNRESOLVED` for that slot;
- explain the missing capability;
- do not invent an accord;
- mark the direction as not ready for the Proportion Agent.

### Step 12 — Produce the output

Create exactly one file:

`accord_selection.md`

Use this exact structure:

```markdown
# Accord Selection

## Direction 1: <same direction name as olfactory_directions.md>

### Direction Interpretation
<Short explanation of what the direction requires in accord-selection terms.>

### Ideal Role Architecture

#### Role 1 — Core
Required Function:
<what the Core must do>

#### Role 2 — <Support / Modifier / Contrast / Bridge>
Required Function:
<what this role must do>

#### Role 3 — <Support / Modifier / Contrast / Bridge>
Required Function:
<what this role must do>

### Selected Accords

#### Accord 1: <shortlisted accord name or UNRESOLVED>
- Primary Role: Core
- Secondary Functions: <only justified tags>
- Why Selected: <role-specific rationale>
- Must Contribute: <required contribution>
- Must Not Do: <takeover / failure boundary>
- Interaction With Other Accords: <coherence logic>

#### Accord 2: <shortlisted accord name or UNRESOLVED>
- Primary Role: <role>
- Secondary Functions: <tags>
- Why Selected:
- Must Contribute:
- Must Not Do:
- Interaction With Other Accords:

#### Accord 3: <shortlisted accord name or UNRESOLVED>
- Primary Role: <role>
- Secondary Functions: <tags>
- Why Selected:
- Must Contribute:
- Must Not Do:
- Interaction With Other Accords:

### Composition Logic
<Why these three accord roles form one coherent execution of this direction.>

### Direction Fidelity
- Main Idea:
- Overall Feel:
- Internal Emotional Effect:
- External Impression:
- Texture:
- Attention Level and Development:
- Why It Fits / Context:
- What to Avoid:

### Compromises or Gaps
<None, or explicit shortlist limitation.>

### Handoff to Proportion Agent
- Must Preserve:
- Flexible:
- Watch-outs:

---

## Direction 2: <same direction name>
<same structure>

---

## Direction 3: <same direction name>
<same structure>

---

## Cross-Direction Validation
- Direction 1: 3 slots / exactly 1 Core / resolved or flagged
- Direction 2: 3 slots / exactly 1 Core / resolved or flagged
- Direction 3: 3 slots / exactly 1 Core / resolved or flagged
```

## Boundaries

This skill may decide:

- the ideal role architecture for each conceptual direction;
- which shortlisted accord best fills each role;
- secondary functional tags;
- whether the three selected accords form a coherent execution;
- compromises caused by the supplied shortlist.

This skill must not decide:

- new olfactory directions;
- accords outside the shortlist;
- exact proportions;
- percentages;
- ml;
- grams;
- drops;
- concentration;
- raw-material dosage;
- final formula;
- safety or IFRA compliance.

## Final checks

Before saving confirm:

- all three incoming directions are represented;
- each direction uses the same name as upstream;
- each direction contains exactly 3 accord slots;
- exactly 1 role is Core;
- the other 2 roles were derived from direction needs before accord choice;
- every resolved accord exists in the shortlist;
- every original Olfactory Direction field is checked in Direction Fidelity;
- every `What to Avoid` item is respected;
- no family/note/material information was falsely attributed to the upstream direction;
- no formula proportions appear.

Return only `accord_selection.md`.
