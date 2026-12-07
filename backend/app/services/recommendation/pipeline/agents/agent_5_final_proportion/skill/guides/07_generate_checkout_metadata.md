# Generate Checkout Metadata

## ID
rec_01 / rec_02 / rec_03.

## Rank
Preserve supplied rank; otherwise direction position.

## Match score
Preserve deterministic supplied value.
If absent, generate an integer in the allowed rank band.

## Name
Short, premium, understandable fragrance-concept name.

## Short description
One sentence describing what the customer can expect emotionally/olfactorily.

## Fragrance family
Customer-facing family derived from the final structure.

## visual_family_id
Exactly one approved enum value.

## personality_tags
Exactly three approved unique tags.

Do not expose:
- Core;
- Support;
- Modifier;
- ratios;
- internal reasoning
inside the customer-facing name or description.
