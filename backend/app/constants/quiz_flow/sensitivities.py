import enum

class SensitivityKey(str, enum.Enum):
    MIGRAINE = "s1"
    RESPIRATORY_IRRITATION = "s2"
    SKIN_SENSITIVITY = "s3"
    BODY_ODOUR_AMPLIFICATION = "s4"
    STRONG_INTENSE_SMELLS = "s5"

SENSITIVITY_DISPLAY_NAMES = {
    SensitivityKey.MIGRAINE: "Migraine",
    SensitivityKey.RESPIRATORY_IRRITATION: "Respiratory Irritation",
    SensitivityKey.SKIN_SENSITIVITY: "Skin Sensitivity",
    SensitivityKey.BODY_ODOUR_AMPLIFICATION: "Body Odour Amplification",
    SensitivityKey.STRONG_INTENSE_SMELLS: "Strong / Intense Smells",
}

# Maps SensitivityFilter DB boolean columns to canonical snake_case keys.
SENSITIVITY_CANONICAL_COLUMNS: dict[str, str] = {
    "has_migraine_issues": SensitivityKey.MIGRAINE.name.lower(),
    "has_respiratory_issues": SensitivityKey.RESPIRATORY_IRRITATION.name.lower(),
    "has_skin_sensitivity": SensitivityKey.SKIN_SENSITIVITY.name.lower(),
    "has_strong_smell_discomfort": SensitivityKey.STRONG_INTENSE_SMELLS.name.lower(),
    "has_body_odour_concern": SensitivityKey.BODY_ODOUR_AMPLIFICATION.name.lower(),
}
