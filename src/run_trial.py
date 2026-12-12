from __future__ import annotations

from typing import Any, Mapping

from psyflow import StimUnit, next_trial_id, set_trial_context

from .rating_phase import run_integer_rating
from .utils import choice_answer, choice_strategy, resolve_outcome


def run_trial(
    win,
    kb,
    settings,
    condition,
    stim_bank,
    trigger_runtime,
    plan_by_item,
    block_id=None,
    block_idx=None,
):
    """Run one realistic dilemma, choice, contingent outcome, and evaluation."""

    item_key = str(condition)
    if not isinstance(plan_by_item, Mapping) or item_key not in plan_by_item:
        raise KeyError(f"No trial plan registered for condition {item_key!r}")
    plan = dict(plan_by_item[item_key])
    item_id = str(plan["item_id"])
    environment = str(plan["environment"])
    action_strategy = str(plan["action_strategy"])
    trial_id = int(next_trial_id())
    block_name = str(block_id or "moral_learning")
    block_index = int(block_idx or 0)
    factors = {
        "item_id": item_id,
        "item_index": int(plan["item_index"]),
        "environment": environment,
        "action_strategy": action_strategy,
        "block_idx": block_index,
    }
    data: dict[str, Any] = {
        "trial_id": trial_id,
        "block_id": block_name,
        "block_idx": block_index,
        "condition": item_id,
        "condition_id": item_id,
        **factors,
        "moral_rating": None,
        "choice_key": "",
        "choice_answer": None,
        "choice_strategy": None,
        "choice_rt": None,
        "reinforced_strategy": environment.removesuffix("_success"),
        "outcome_valence": None,
        "environment_aligned": None,
        "outcome_rating": None,
        "outcome_stim_id": None,
        "outcome_rating_rt": None,
        "outcome_rating_adjustments": 0,
        "outcome_rating_timed_out": False,
        "outcome_rating_step_limit": False,
    }

    moral_keys = dict(settings.rating_keys)
    moral_result = run_integer_rating(
        win=win,
        kb=kb,
        settings=settings,
        stim_bank=stim_bank,
        trigger_runtime=trigger_runtime,
        trial_data=data,
        trial_id=trial_id,
        block_id=block_name,
        condition_id=item_id,
        task_factors=factors,
        rating_kind="moral_judgment",
        narrative_stim_id=str(plan["scenario_stim"]),
        prompt_stim_id="moral_rating_prompt",
        scale_stim_id="moral_scale_labels",
        scale=dict(settings.moral_rating),
        deadline_s=float(settings.moral_rating_deadline_s),
        onset_trigger=settings.triggers.get("moral_judgment_onset"),
        response_triggers={
            str(moral_keys["decrement"]): settings.triggers.get("moral_decrement"),
            str(moral_keys["increment"]): settings.triggers.get("moral_increment"),
            str(moral_keys["coarse_decrement"]): settings.triggers.get("moral_coarse_decrement"),
            str(moral_keys["coarse_increment"]): settings.triggers.get("moral_coarse_increment"),
            str(moral_keys["confirm"]): settings.triggers.get("moral_confirm"),
        },
        timeout_trigger=settings.triggers.get("moral_timeout"),
    )
    data.update(
        moral_rating=moral_result["rating"],
        moral_rating_rt=moral_result["rating_rt"],
        moral_rating_adjustments=moral_result["rating_adjustment_count"],
        moral_rating_timed_out=moral_result["rating_timed_out"],
        moral_rating_step_limit=moral_result["rating_step_limit"],
    )

    choice_keys = dict(settings.choice_keys)
    valid_choice_keys = [str(choice_keys["yes"]), str(choice_keys["no"])]
    choice = StimUnit("decision_choice", win, kb, runtime=trigger_runtime).add_stim(
        stim_bank.get(str(plan["question_stim"])),
        stim_bank.get("choice_yes"),
        stim_bank.get("choice_no"),
    )
    set_trial_context(
        choice,
        trial_id=trial_id,
        phase="decision_choice",
        deadline_s=float(settings.choice_deadline_s),
        valid_keys=valid_choice_keys,
        block_id=block_name,
        condition_id=item_id,
        task_factors={**factors, "stage": "decision_choice"},
        stim_id=f"{plan['question_stim']}+choice_yes+choice_no",
        stim_features={**factors, "response_mode": "yes_no"},
    )
    choice.capture_response(
        keys=valid_choice_keys,
        duration=float(settings.choice_deadline_s),
        onset_trigger=settings.triggers.get("choice_onset"),
        response_trigger={
            str(choice_keys["yes"]): settings.triggers.get("choice_yes"),
            str(choice_keys["no"]): settings.triggers.get("choice_no"),
        },
        timeout_trigger=settings.triggers.get("choice_timeout"),
        terminate_on_response=True,
    ).to_dict(data)
    response_key = str(choice.get_state("response", "") or "")
    answer = choice_answer(response_key, choice_keys)
    strategy = choice_strategy(answer, action_strategy)
    data.update(
        choice_key=response_key,
        choice_answer=answer,
        choice_strategy=strategy,
        choice_rt=choice.get_state("rt", None) if answer else None,
        choice_timed_out=answer is None,
    )
    if answer is None or strategy is None:
        timeout_unit = StimUnit("choice_timeout_notice", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get("choice_timeout_notice")
        )
        set_trial_context(
            timeout_unit,
            trial_id=trial_id,
            phase="choice_timeout_notice",
            deadline_s=float(settings.timeout_notice_s),
            valid_keys=[],
            block_id=block_name,
            condition_id=item_id,
            task_factors={**factors, "stage": "choice_timeout_notice"},
            stim_id="choice_timeout_notice",
        )
        timeout_unit.show(duration=float(settings.timeout_notice_s)).to_dict(data)
        return data

    outcome = resolve_outcome(strategy, environment)
    data.update(outcome)
    outcome_stim_id = str(plan["outcome_stims"][f"{answer}_{outcome['outcome_valence']}"])
    outcome_keys = dict(settings.rating_keys)
    outcome_result = run_integer_rating(
        win=win,
        kb=kb,
        settings=settings,
        stim_bank=stim_bank,
        trigger_runtime=trigger_runtime,
        trial_data=data,
        trial_id=trial_id,
        block_id=block_name,
        condition_id=item_id,
        task_factors={**factors, "choice_answer": answer, "choice_strategy": strategy, **outcome},
        rating_kind="outcome_evaluation",
        narrative_stim_id=outcome_stim_id,
        prompt_stim_id="outcome_rating_prompt",
        scale_stim_id="outcome_scale_labels",
        scale=dict(settings.outcome_rating),
        deadline_s=float(settings.outcome_rating_deadline_s),
        onset_trigger=settings.triggers.get(f"{outcome['outcome_valence']}_outcome_onset"),
        response_triggers={
            str(outcome_keys["decrement"]): settings.triggers.get("outcome_decrement"),
            str(outcome_keys["increment"]): settings.triggers.get("outcome_increment"),
            str(outcome_keys["coarse_decrement"]): settings.triggers.get("outcome_coarse_decrement"),
            str(outcome_keys["coarse_increment"]): settings.triggers.get("outcome_coarse_increment"),
            str(outcome_keys["confirm"]): settings.triggers.get("outcome_confirm"),
        },
        timeout_trigger=settings.triggers.get("outcome_timeout"),
    )
    data.update(
        outcome_stim_id=outcome_stim_id,
        outcome_rating=outcome_result["rating"],
        outcome_rating_rt=outcome_result["rating_rt"],
        outcome_rating_adjustments=outcome_result["rating_adjustment_count"],
        outcome_rating_timed_out=outcome_result["rating_timed_out"],
        outcome_rating_step_limit=outcome_result["rating_step_limit"],
    )
    return data
