from __future__ import annotations

import hashlib
from typing import Any, Mapping, Sequence


def assign_environment(subject_id: Any, seed: int, environments: Sequence[str]) -> str:
    """Assign a stable between-participant environment from subject ID and task seed."""

    labels = [str(value) for value in environments]
    if labels != ["cbr_success", "rule_success"]:
        raise ValueError("Expected the canonical CBR and rule environments in assignment order")
    digest = hashlib.sha256(f"{int(seed)}:{subject_id}".encode("utf-8")).digest()
    return labels[int.from_bytes(digest[:8], "big") % len(labels)]


def validate_protocol(task: Mapping[str, Any], stimuli: Mapping[str, Any], mode: str) -> None:
    """Fail before opening a window if the planned trials cannot be reproduced."""
    order = list(task["dilemma_order"])
    items = list(task["conditions"])
    bank = task["dilemma_bank"]
    if len(order) != 13 or len(set(order)) != 13 or set(order) != set(bank):
        raise ValueError("Expected 13 distinct dilemmas with matching materials")
    if mode == "human" and items != order:
        raise ValueError("Human sessions require all 13 dilemmas in the original order")
    if not items or len(set(items)) != len(items) or not set(items).issubset(bank):
        raise ValueError("Invalid session item list")
    if task["total_blocks"] != 1 or task["total_trials"] != len(items):
        raise ValueError("Expected one block matching the configured trial count")
    if task["seed_mode"] != "same_across_sub":
        raise ValueError("Use a fixed seed before hashing the subject ID")
    plans = build_condition_schedule(order, bank, "cbr_success")
    if sum(plan["action_strategy"] == "cbr" for plan in plans) != 8:
        raise ValueError("Expected eight CBR and five rule actions")
    for plan in plans:
        for stim_id in [plan["scenario_stim"], plan["question_stim"], *plan["outcome_stims"].values()]:
            if not str(stimuli.get(stim_id, {}).get("text") or "").strip():
                raise ValueError(f"Missing dilemma text for {stim_id}")


def build_condition_schedule(
    item_ids: Sequence[str], dilemma_bank: Mapping[str, Mapping[str, Any]], environment: str
) -> list[dict[str, Any]]:
    """Build the fixed item-level schedule passed into PsyFlow's block runtime."""

    schedule: list[dict[str, Any]] = []
    for index, raw_item_id in enumerate(item_ids, start=1):
        item_id = str(raw_item_id)
        if item_id not in dilemma_bank:
            raise ValueError(f"Dilemma material not found for {item_id!r}")
        source = dict(dilemma_bank[item_id])
        action_strategy = str(source["action_strategy"])
        if action_strategy not in {"cbr", "rule"}:
            raise ValueError(f"Unsupported action strategy for {item_id}: {action_strategy}")
        schedule.append(
            {
                "item_id": item_id,
                "item_index": index,
                "action_strategy": action_strategy,
                "environment": str(environment),
                "scenario_stim": str(source["scenario_stim"]),
                "question_stim": str(source["question_stim"]),
                "outcome_stims": {
                    f"{answer}_{valence}": f"outcome_{item_id}_{answer}_{valence}"
                    for answer in ("yes", "no")
                    for valence in ("positive", "negative")
                },
            }
        )
    return schedule


def clamp_rating(value: int, scale: Mapping[str, Any]) -> int:
    return min(int(scale["maximum"]), max(int(scale["minimum"]), int(value)))


def update_rating(
    value: int,
    response_key: str,
    scale: Mapping[str, Any],
    rating_keys: Mapping[str, Any],
) -> int:
    delta_by_key = {
        str(rating_keys["decrement"]): -int(scale["step"]),
        str(rating_keys["increment"]): int(scale["step"]),
        str(rating_keys["coarse_decrement"]): -int(scale["coarse_step"]),
        str(rating_keys["coarse_increment"]): int(scale["coarse_step"]),
    }
    return clamp_rating(int(value) + delta_by_key.get(str(response_key), 0), scale)


def choice_answer(response_key: Any, choice_keys: Mapping[str, Any]) -> str | None:
    key = str(response_key or "")
    if key == str(choice_keys["yes"]):
        return "yes"
    if key == str(choice_keys["no"]):
        return "no"
    return None


def choice_strategy(answer: str | None, action_strategy: str) -> str | None:
    if answer not in {"yes", "no"}:
        return None
    if action_strategy not in {"cbr", "rule"}:
        raise ValueError(f"Unsupported action strategy: {action_strategy}")
    if answer == "yes":
        return action_strategy
    return "rule" if action_strategy == "cbr" else "cbr"


def resolve_outcome(strategy: str, environment: str) -> dict[str, Any]:
    reinforced = str(environment).removesuffix("_success")
    if reinforced not in {"cbr", "rule"}:
        raise ValueError(f"Unsupported learning environment: {environment}")
    valence = "positive" if strategy == reinforced else "negative"
    return {
        "reinforced_strategy": reinforced,
        "outcome_valence": valence,
        "environment_aligned": strategy == reinforced,
    }


def summarize_trials(rows: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    choices = [str(row.get("choice_strategy")) for row in rows if row.get("choice_strategy") in {"cbr", "rule"}]
    return {
        "choice_count": len(choices),
        "cbr_choices": sum(value == "cbr" for value in choices),
        "rule_choices": sum(value == "rule" for value in choices),
        "aligned_choices": sum(row.get("environment_aligned") is True for row in rows),
        "moral_rating_count": sum(isinstance(row.get("moral_rating"), (int, float)) for row in rows),
        "outcome_rating_count": sum(isinstance(row.get("outcome_rating"), (int, float)) for row in rows),
    }

