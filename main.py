from __future__ import annotations

import json
from contextlib import nullcontext
from functools import partial
from pathlib import Path

import pandas as pd
from psychopy import core
from psyflow import (
    BlockUnit,
    StimBank,
    StimUnit,
    SubInfo,
    TaskRunOptions,
    TaskSettings,
    context_from_config,
    initialize_exp,
    initialize_triggers,
    load_config,
    parse_task_run_options,
    runtime_context,
)

from src import assign_environment, build_condition_schedule, run_trial, summarize_trials
from src.utils import validate_protocol


MODES = ("human", "qa", "sim")
DEFAULT_CONFIG_BY_MODE = {
    "human": "config/config.yaml",
    "qa": "config/config_qa.yaml",
    "sim": "config/config_scripted_sim.yaml",
}


def run(options: TaskRunOptions) -> None:
    """Run the 13-dilemma moral strategy outcome-learning paradigm."""

    task_root = Path(__file__).resolve().parent
    cfg = load_config(str(options.config_path))
    materials_path = task_root / str(cfg["task_config"]["materials_file"])
    materials = load_config(str(materials_path))
    task_payload = {**cfg["task_config"], **materials["task_config"]}
    stim_payload = {**cfg["stim_config"], **materials["stim_config"]}
    validate_protocol(task_payload, stim_payload, options.mode)

    output_dir: Path | None = None
    runtime_scope = nullcontext()
    runtime_ctx = None
    if options.mode in ("qa", "sim"):
        runtime_ctx = context_from_config(task_dir=task_root, config=cfg, mode=options.mode)
        output_dir = runtime_ctx.output_dir
        runtime_scope = runtime_context(runtime_ctx)

    with runtime_scope:
        if options.mode in ("qa", "sim"):
            participant_id = f"{options.mode}115"
            if runtime_ctx is not None and runtime_ctx.session is not None:
                participant_id = str(runtime_ctx.session.participant_id or participant_id)
            subject_data = {"subject_id": participant_id}
        else:
            subject_data = SubInfo(cfg["subform_config"]).collect()

        settings = TaskSettings.from_dict(task_payload)
        settings.add_subinfo(subject_data)
        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            settings.save_path = str(output_dir)
            prefix = "qa" if options.mode == "qa" else "sim"
            settings.res_file = str(output_dir / f"{prefix}_trace.csv")
            settings.log_file = str(output_dir / f"{prefix}_psychopy.log")
            settings.json_file = str(output_dir / f"{prefix}_settings.json")

        settings.triggers = cfg["trigger_config"]
        provenance = {
            "subject_id": str(subject_data["subject_id"]),
            "run_mode": options.mode,
            "schedule_seed": int(settings.overall_seed),
            "synthetic_fixture": options.mode != "human",
        }
        environment = assign_environment(
            subject_data["subject_id"], int(settings.overall_seed), settings.environments
        )
        schedule = build_condition_schedule(
            settings.conditions,
            settings.dilemma_bank,
            environment,
        )
        plan_by_item = {str(plan["item_id"]): dict(plan) for plan in schedule}
        trigger_runtime = (
            initialize_triggers(mock=True)
            if options.mode in ("qa", "sim")
            else initialize_triggers(cfg)
        )
        win, kb = initialize_exp(settings)
        stim_bank = StimBank(win, stim_payload).preload_all()
        settings.save_to_json()

        trigger_runtime.send(settings.triggers.get("exp_onset"))
        StimUnit("instruction", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get("instruction_text")
        ).wait_and_continue(keys=[str(settings.continue_key)])

        all_rows: list[dict] = []
        block = (
            BlockUnit(
                block_id="moral_learning",
                block_idx=0,
                settings=settings,
                window=win,
                keyboard=kb,
                seed=int(settings.overall_seed),
            )
            .add_condition([str(plan["item_id"]) for plan in schedule])
            .on_start(lambda _: trigger_runtime.send(settings.triggers.get("block_onset")))
            .on_end(lambda _: trigger_runtime.send(settings.triggers.get("block_end")))
            .run_trial(
                partial(
                    run_trial,
                    stim_bank=stim_bank,
                    trigger_runtime=trigger_runtime,
                    plan_by_item=plan_by_item,
                    block_id="moral_learning",
                    block_idx=0,
                )
            )
        )
        block.to_dict(all_rows)
        for row in all_rows:
            row.update(provenance)

        result_path = Path(settings.res_file)
        result_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(all_rows).to_csv(result_path, index=False)
        summary = summarize_trials(all_rows)
        summary.update(environment=environment, **provenance)
        result_path.with_name(f"{result_path.stem}_moral_learning_summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        trigger_runtime.send(settings.triggers.get("good_bye_onset"))
        StimUnit("good_bye", win, kb, runtime=trigger_runtime).add_stim(
            stim_bank.get_and_format("good_bye_text", **summary)
        ).wait_and_continue(keys=[str(settings.continue_key)])
        trigger_runtime.send(settings.triggers.get("exp_end"))
        trigger_runtime.close()
        win.close()
        core.quit()


def main() -> None:
    run(
        parse_task_run_options(
            task_root=Path(__file__).resolve().parent,
            description="Run the Moral Strategy Outcome-Learning Task.",
            default_config_by_mode=DEFAULT_CONFIG_BY_MODE,
            modes=MODES,
        )
    )


if __name__ == "__main__":
    main()
