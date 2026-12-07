"""Read-only reference & mapping tables for accord scoring.

Seeded once during fresh database initialization; never written to at runtime.
"""

from app.models.accord_scoring.reference.master_accord_table import MasterAccordTable
from app.models.accord_scoring.reference.master_climate_table import MasterClimateTable
from app.models.accord_scoring.reference.master_climate_accord_mapping import MasterClimateAccordMapping
from app.models.accord_scoring.reference.master_gender_table import MasterGenderTable
from app.models.accord_scoring.reference.master_perception_table import MasterPerceptionTable
from app.models.accord_scoring.reference.master_perception_accord_mapping import MasterPerceptionAccordMapping
from app.models.accord_scoring.reference.master_personality_table import MasterPersonalityTable
from app.models.accord_scoring.reference.master_personality_accord_mapping import MasterPersonalityAccordMapping
from app.models.accord_scoring.reference.master_sensitivity_table import MasterSensitivityTable
from app.models.accord_scoring.reference.master_sensitivity_accord_mapping import MasterSensitivityAccordMapping

__all__ = [
    "MasterAccordTable",
    "MasterClimateTable",
    "MasterClimateAccordMapping",
    "MasterGenderTable",
    "MasterPerceptionTable",
    "MasterPerceptionAccordMapping",
    "MasterPersonalityTable",
    "MasterPersonalityAccordMapping",
    "MasterSensitivityTable",
    "MasterSensitivityAccordMapping",
]
