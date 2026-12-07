"""Centralized Operations Configuration File.

Defines all 9 production stages, stage codes, display titles, button labels, and pipeline settings.
"""

OPS_STAGES = {
    1: {
        "stage_code": 1,
        "stage_name": "Step 1: OID Label Click",
        "action_button_label": "Print OID Label",
        "description": "Pull order, assign OID, and print physical tracking sticker."
    },
    2: {
        "stage_code": 2,
        "stage_name": "Step 2: Ethanol Filling Button Click",
        "action_button_label": "Fill Ethanol",
        "description": "Pump base ethanol mixer into bottle."
    },
    3: {
        "stage_code": 3,
        "stage_name": "Step 3: Accord Filling Button Click",
        "action_button_label": "Fill Accords",
        "description": "Automated accord syringe injection."
    },
    4: {
        "stage_code": 4,
        "stage_name": "Step 4: Sealing Button Click",
        "action_button_label": "Seal Bottle",
        "description": "Pneumatic capping and crimping tooling."
    },
    5: {
        "stage_code": 5,
        "stage_name": "Step 5: Stirring Button Click",
        "action_button_label": "Stir Bottle",
        "description": "High-speed mechanical agitation and mixing."
    },
    6: {
        "stage_code": 6,
        "stage_name": "Step 6: Freezing Status (Stationary Phase)",
        "action_button_label": "Move to Freezer",
        "description": "Industrial freezing unit maturation phase."
    },
    7: {
        "stage_code": 7,
        "stage_name": "Step 7: Packing Button Click",
        "action_button_label": "Pack Bottles",
        "description": "Pull matured bottles from freezer and pack into boxes."
    },
    8: {
        "stage_code": 8,
        "stage_name": "Step 8: Labeling Button Click",
        "action_button_label": "Print Shipping Label",
        "description": "Generate and print final external carrier shipping label."
    },
    9: {
        "stage_code": 9,
        "stage_name": "Step 9: Shipping Button Click (Completed)",
        "action_button_label": "Dispatch & Ship Order",
        "description": "Hand physical packages to courier driver and finalize order."
    }
}
