from __future__ import annotations

from typing import Any, Mapping

from psyflow import StimUnit, set_trial_context

from .utils import update_rating


def run_integer_rating(
    *,
    win,
    kb,
    settings,
    stim_bank,
    trigger_runtime,
    trial_data: dict[str, Any],
    trial_id: int,
    block_id: str,
    condition_id: str,
    task_factors: Mapping[str, Any],
    rating_kind: str,
    narrative_stim_id: str,
    prompt_stim_id: str,
    scale_stim_id: str,
    scale: Mapping[str, Any],
    deadline_s: float,
    onset_trigger: int | None,
    response_triggers: Mapping[str, int | None],
    timeout_trigger: int | None,
) -> dict[str, Any]:
    """Run an integer-preserving keyboard analogue of the source Qualtrics slider."""

    rating_keys = dict(settings.rating_keys)
    valid_keys = [
        str(rating_keys["decrement"]),
        str(rating_keys["increment"]),
        str(rating_keys["coarse_decrement"]),
        str(rating_keys["coarse_increment"]),
        str(rating_keys["confirm"]),
    ]
    current_value = int(scale["initial"])
    remaining = float(deadline_s)
    total_rt = 0.0
    adjustment_count = 0
    confirmed = False

    for step_index in range(1, int(settings.max_adjustment_steps) + 1):
        unit_label = f"{rating_kind}_step_{step_index:03d}"
        unit = StimUnit(unit_label, win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get(narrative_stim_id),
            stim_bank.get(prompt_stim_id),
            stim_bank.get(scale_stim_id),
            stim_bank.get_and_format("rating_value", value=current_value),
            stim_bank.get("rating_hint"),
        )
        factors = {
            **dict(task_factors),
            "stage": rating_kind,
            "rating_kind": rating_kind,
            "current_value": current_value,
            "rating_minimum": int(scale["minimum"]),
            "rating_maximum": int(scale["maximum"]),
            "step_index": step_index,
        }
        set_trial_context(
            unit,
            trial_id=trial_id,
            phase=rating_kind,
            deadline_s=remaining,
            valid_keys=valid_keys,
            block_id=block_id,
            condition_id=condition_id,
            task_factors=factors,
            stim_id=f"{narrative_stim_id}+{prompt_stim_id}+{scale_stim_id}+rating_value+rating_hint",
            stim_features=factors,
        )
        unit.capture_response(
            keys=valid_keys,
            duration=remaining,
            onset_trigger=onset_trigger if step_index == 1 else None,
            response_trigger=dict(response_triggers),
            timeout_trigger=timeout_trigger,
            terminate_on_response=True,
        ).to_dict(trial_data)
        response = str(unit.get_state("response", "") or "")
        rt = unit.get_state("rt", None)
        if isinstance(rt, (int, float)):
            total_rt += float(rt)
            remaining -= float(rt)
        else:
            break
        if response == str(rating_keys["confirm"]):
            confirmed = True
            break
        if response in valid_keys[:-1]:
            current_value = update_rating(current_value, response, scale, rating_keys)
            adjustment_count += 1
            if remaining <= 0:
                break
            continue
        break

    step_limit = adjustment_count == int(settings.max_adjustment_steps) and remaining > 0
    return {
        "rating": current_value if confirmed else None,
        "rating_rt": total_rt if confirmed else None,
        "rating_adjustment_count": adjustment_count,
        "rating_confirmed": confirmed,
        "rating_timed_out": not confirmed and not step_limit,
        "rating_step_limit": step_limit,
    }

