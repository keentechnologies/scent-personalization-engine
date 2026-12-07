import math
from typing import Dict, Any

class DispenserKinematics:
    @staticmethod
    def calculate_dynamic_offset(
        current_volume_ml: float,
        max_capacity_ml: float = 30.00,
        base_offset_mm: float = 7.00,
        mm_per_ml: float = 3.60
    ) -> float:
        """
        Calculates the exact physical gap (mm) from Top Home position to the current top of the syringe handle.
        Formula: base_offset_mm + (max_capacity_ml - current_volume_ml) * mm_per_ml
        """
        volume_used_previously = max(0.0, max_capacity_ml - current_volume_ml)
        distance_handle_dropped_mm = volume_used_previously * mm_per_ml
        dynamic_offset_mm = base_offset_mm + distance_handle_dropped_mm
        return round(dynamic_offset_mm, 2)

    @staticmethod
    def calculate_shortest_rotation(current_slot: int, target_slot: int, total_slots: int = 25) -> Dict[str, Any]:
        """
        Calculates shortest path rotation (Clockwise vs Counter-Clockwise) between carousel slots.
        """
        current = current_slot % total_slots
        target = target_slot % total_slots
        delta = target - current

        if delta > total_slots / 2:
            delta -= total_slots
        elif delta < -total_slots / 2:
            delta += total_slots

        direction = "CW" if delta > 0 else "CCW"
        steps_per_slot = int(3200 * (360.0 / total_slots) / 360.0)  # 128 steps per slot at 1/16 microstepping
        total_steps = abs(delta) * steps_per_slot

        return {
            "from_slot": current,
            "target_slot": target,
            "delta_slots": delta,
            "direction": direction,
            "total_steps": total_steps
        }

kinematics = DispenserKinematics()
