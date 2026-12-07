# Final JSON Validation

Validate:

## Top-level
- request_id exists
- recommendations exists
- exactly 3 recommendations

## Per recommendation
- id correct
- rank correct
- 3 exact accord names
- 3 exact upstream roles
- all ml > 0
- all ml have <= 2 decimals
- ml sum exactly 10.00
- total_accord_ml = 10.00
- match score in correct band
- non-empty name
- non-empty short_description
- non-empty fragrance_family
- valid visual_family_id
- exactly 3 unique valid personality tags

## Forbidden
- fourth accord
- ethanol/fixative formula
- IFRA claim
- medical safety claim
- Markdown
- commentary outside JSON
