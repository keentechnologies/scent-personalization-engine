# Checkout Output Contract

Each recommendation must contain:

- id
- rank
- match_score
- name
- short_description
- fragrance_family
- visual_family_id
- personality_tags

In addition, Final Proportion adds:

- accord_1_nm
- accord_1_role
- accord_1_ml
- accord_2_nm
- accord_2_role
- accord_2_ml
- accord_3_nm
- accord_3_role
- accord_3_ml
- total_accord_ml

## Recommendation IDs

- rec_01
- rec_02
- rec_03

## Match-score bands

- rank 1: integer 90–95
- rank 2: integer 85–90
- rank 3: integer 80–85

The score is checkout presentation metadata, not a scientific probability.

## Name

Generated from the final direction and accords.

## Short description

One customer-facing sentence.

## Fragrance family

Generated from the actual final structure, then mapped to one allowed `visual_family_id`.

## Personality tags

Exactly three unique allowed tags.
