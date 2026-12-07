---
name: olfactory-direction
description: Create three clearly different fragrance concepts from Crafted Sprays target_user.md and emotional_intent.md. Use after those two files are complete and before accords or quantities are chosen. Save the result as olfactory_directions.md. Do not choose notes, ingredients, accords, fragrance families, or amounts.
---

# Olfactory Direction

Turn the wearer profile and emotional goal into three clear fragrance concepts.

A direction explains **what the fragrance should feel like and do**. It does not explain **what it should be made from**.

## Read these inputs

Read:

1. `target_user.md`
2. `emotional_intent.md`

If either file is missing or empty, stop and report the problem. Do not guess the missing information.

## Read these instruction files

Read all six before writing the output:

1. `references/01_understand_the_brief.md`
2. `references/02_build_a_direction.md`
3. `references/03_use_context_and_constraints.md`
4. `references/04_make_three_different_options.md`
5. `references/05_plain_language_and_boundaries.md`
6. `references/06_output_format_and_checks.md`

Read `references/07_examples.md` if you need examples.

## What to do

1. Write down the facts about the wearer.
2. Write down how they want to feel.
3. Write down how they want other people to see them.
4. Write down where the fragrance will be worn.
5. Write down climate and sensitivity limits.
6. Decide which facts are essential and which only add detail.
7. Create three different ways a fragrance could meet the same brief.
8. Describe each option using the required fields.
9. Compare the options and rewrite any two that are basically the same.
10. Save the final answer as `olfactory_directions.md`.

## Rules

- Use normal words. If a phrase would confuse a product manager or developer, rewrite it.
- Explain every abstract word. Do not write only “bright,” “deep,” “clean,” or “warm.” Say what that means in this direction.
- Keep every direction connected to the actual input.
- Make the three directions different in idea, not just stronger or weaker.
- Do not choose notes, ingredients, accords, fragrance families, or quantities.
- Do not change facts produced by earlier steps.
- Do not promise that a fragrance is medically safe.

## Output

Create exactly one file: `olfactory_directions.md`.

It must contain exactly three directions in the format defined in `references/06_output_format_and_checks.md`.
