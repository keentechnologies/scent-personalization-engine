# Using Accord Briefs

## Purpose

Accord Briefs translate each stocked accord into the same conceptual language used by `olfactory_directions.md`.

The Accord Selection skill must use the brief to answer:

- Can this accord express the required Main Idea?
- Can it support the Overall Feel?
- Does it fit the internal emotional objective?
- Does it fit the desired external impression?
- Does it create the required Texture?
- Does its behaviour support Attention Level and Development?
- Is it compatible with Why It Fits / context?
- Does it avoid the failures listed under What to Avoid?
- Which primary role can it credibly perform?
- Which secondary functions can it credibly perform?

## Mandatory evidence rule

Accord names are not evidence.

Never infer production characteristics from names such as:
- OceanBreeze
- Earthbound
- FloralMirage
- OmbreNoir
- CoffeeRush

Even names that resemble conventional materials or flowers must be treated as the identity of the stocked accord, not proof of exact composition or performance.

## Evidence hierarchy

Prefer:

1. supplier/manufacturer technical or olfactory description;
2. internal smelling/evaluation;
3. approved internal product knowledge;
4. derived semantic interpretation from the above.

Do not use:
- name-only inference;
- guessed family;
- guessed top/heart/base behaviour;
- guessed diffusion or longevity.

## Selection eligibility

For automatic production selection, an accord brief should contain enough verified information to evaluate the role.

If the brief is too incomplete:

`characterisation_status = insufficient`

The agent must not invent missing information.

## Runtime shortlist rule

The knowledge base defines what an accord means.

The runtime shortlist defines whether the accord is eligible for the current user.

An accord must satisfy both:

`present in accord knowledge base`
AND
`present in runtime shortlist`

before it can be selected.
