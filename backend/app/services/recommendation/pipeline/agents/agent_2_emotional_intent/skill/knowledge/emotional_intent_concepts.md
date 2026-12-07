# Emotional Intent Concepts

This file defines what the classification and routing concepts mean semantically.

The numeric thresholds themselves are upstream and must not be recreated here.

## reinforcement_emotion

A descriptive that is already strongly supported by the wearer profile.

### Interpretation
This quality can credibly form part of the wearer's expressed identity.

### Typical use
Often useful in external perception, where the wearer may want to reinforce something already natural to them.

### Important
Reinforcement does not mean "must dominate."

---

## supporting_emotion

A descriptive that is reasonably compatible with the wearer profile without being overwhelmingly defining.

### Interpretation
This quality can add believable nuance to internal or external intent.

### Important
Supporting emotions should not automatically receive equal emphasis to stronger reinforcement signals.

---

## weak_secondary_emotion

A descriptive with weaker natural support.

### Interpretation
It may be meaningful as a secondary desired feeling rather than a defining outward identity.

### Important
Do not present it as something the wearer already strongly embodies.

---

## aspirational_emotion

A descriptive that is relatively weakly represented by the current personality profile but meaningful as a desired state.

### Interpretation
This is especially useful for answering:
"How does the wearer want the fragrance experience to make them feel?"

### Important
Aspiration is not contradiction.

A person can want to feel more bold, expressive, warm, grounded, or energetic precisely because it is not already their dominant natural state.

---

## usually_ignore

A descriptive that preprocessing has determined should not normally influence synthesis.

### Rule
Do not use it unless the orchestrator explicitly indicates a fail-safe or exception.

---

# Routing concepts

## internal_feeling

The descriptive contributes to:
"How they want to feel."

Use experiential wording.

Example:
"wants to feel more self-assured and energized"

Not:
"is confident and energizing"

---

## external_perception

The descriptive contributes to:
"How they want to be perceived."

Use social-impression wording.

Example:
"wants to come across as polished and approachable"

---

## both

The descriptive may contribute to both sides.

Its wording should still change by perspective.

Example: `confident`

Internal:
"wants to feel more self-assured"

External:
"wants to project confidence and composure"

Do not simply copy the same phrase twice.

---

## none

The descriptive does not participate in normal synthesis.

---

# Source field

`source` is metadata about where the descriptive originated.

It may help explain context but must never override `question_assignment`.

The code layer has already resolved routing.
