"""Headless protocol tests. No PsychoPy window or participant data required."""
from pathlib import Path
from types import SimpleNamespace
import importlib
import random
import sys

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return yaml.safe_load((ROOT / "config" / name).read_text(encoding="utf-8"))


BASE = read("config.yaml")
MATERIALS = read("materials.yaml")
TASK = {**BASE["task"], **MATERIALS["task"]}
STIMS = MATERIALS["stimuli"]


@pytest.fixture
def protocol(monkeypatch):
    # Import the real orchestration with only the window-facing API stubbed.
    fake = SimpleNamespace(next_trial_id=lambda: 77, set_trial_context=lambda *a, **kw: None, StimUnit=None)
    monkeypatch.setitem(sys.modules, "psyflow", fake)
    monkeypatch.syspath_prepend(str(ROOT))
    modules = ("src", "src.utils", "src.run_trial", "src.rating_phase", "responders", "responders.task_sampler")
    before = {name: sys.modules.pop(name, None) for name in modules}
    try:
        yield importlib.import_module("src.utils")
    finally:
        for name, original in before.items():
            sys.modules.pop(name, None)
            if original is not None:
                sys.modules[name] = original


def test_seed_and_all_feedback_branches(protocol):
    protocol.validate_protocol(TASK, STIMS, "human")
    assert protocol.assign_environment(115, TASK["overall_seed"], TASK["environments"]) == "rule_success"
    seen = set()
    for environment in TASK["environments"]:
        plans = protocol.build_condition_schedule(TASK["conditions"], TASK["dilemma_bank"], environment)
        for plan in plans:
            for answer in ("yes", "no"):
                strategy = protocol.choice_strategy(answer, plan["action_strategy"])
                outcome = protocol.resolve_outcome(strategy, environment)
                assert outcome["environment_aligned"] == (environment == strategy + "_success")
                valence = outcome["outcome_valence"]
                stim = plan["outcome_stims"][f"{answer}_{valence}"]
                assert STIMS[stim]["color"] == ("#16803C" if valence == "positive" else "#B42318")
                seen.add(stim)
    assert len(seen) == 52


@pytest.mark.parametrize("name,mode", [("qa", "qa"), ("scripted_sim", "sim"), ("sampler_sim", "sim")])
def test_profiles_are_never_human(protocol, name, mode):
    config = read(f"config_{name}.yaml")
    task = {**config["task"], **MATERIALS["task"]}
    protocol.validate_protocol(task, STIMS, mode)
    assert config["triggers"]["map"] == BASE["triggers"]["map"]
    assert config["timing"] == BASE["timing"]
    with pytest.raises(ValueError, match="Human"):
        protocol.validate_protocol(task, STIMS, "human")


def test_reject_invalid_materials(protocol):
    with pytest.raises(ValueError, match="Missing dilemma text"):
        protocol.validate_protocol(TASK, {**STIMS, "outcome_rope_ladder_no_positive": {}}, "human")
    with pytest.raises(ValueError, match="Human"):
        protocol.validate_protocol({**TASK, "conditions": TASK["conditions"][::-1]}, STIMS, "human")


def test_sampler_crosses_actions_and_framing(protocol, monkeypatch):
    monkeypatch.setitem(sys.modules, "psyflow.sim.contracts", SimpleNamespace(
        Action=SimpleNamespace, Feedback=object, Observation=object, SessionInfo=object))
    sampler = importlib.import_module("responders.task_sampler").TaskSamplerResponder()
    sampler.start_session(None, random.Random(115116))
    pairs = set()
    for index, item in enumerate(read("config_sampler_sim.yaml")["task"]["conditions"], 1):
        observation = SimpleNamespace(trial_id=index, valid_keys=["f", "j"],
                                      task_factors={"stage": "decision_choice", "item_index": index})
        key = sampler.act(observation).key
        assert sampler._target(observation, "moral_judgment") in (30, 70)
        pairs.add((key, TASK["dilemma_bank"][item]["action_strategy"]))
    assert len(pairs) == 4


@pytest.mark.parametrize("actions,limit", [
    (["pageup"] * 6 + ["left", "space", "f", "space"], 205),
    ([None, None], 205),
    (["right", "j", "left"], 1)
])
def test_trial_branches(protocol, monkeypatch, actions, limit):
    events = iter(actions)
    labels = []

    class Unit:
        def __init__(self, label, *args, **kwargs):
            labels.append(label)

        def add_stim(self, *args):
            return self

        def capture_response(self, **kw):
            key = next(events)
            assert key in kw["keys"] or key is None
            self.state = {"response": key, "rt": 0.125 if key else None}
            return self

        def show(self, **kw):
            return self

        def to_dict(self, data):
            pass

        def get_state(self, name, default):
            return self.state.get(name, default)

    for module in ("src.run_trial", "src.rating_phase"):
        monkeypatch.setattr(sys.modules[module], "StimUnit", Unit)
    plan = protocol.build_condition_schedule(["rope_ladder"], TASK["dilemma_bank"], "cbr_success")[0]
    settings = SimpleNamespace(**{**TASK, **BASE["timing"], "max_adjustment_steps": limit},
                               triggers=BASE["triggers"]["map"])
    bank = SimpleNamespace(get=str, get_and_format=lambda name, **kw: name)
    row = sys.modules["src"].run_trial(None, None, settings, "rope_ladder", bank, None, {"rope_ladder": plan})
    assert row["trial_id"] == 77
    if actions[0] is None:
        assert row["moral_rating_timed_out"] and row["choice_timed_out"]
        assert row["choice_strategy"] is row["outcome_valence"] is row["outcome_rating"] is None
        assert row["outcome_stim_id"] is row["outcome_rating_rt"] is None
        assert not row["outcome_rating_timed_out"]
        assert labels[-1] == "choice_timeout_notice"
    elif limit == 1:
        assert row["moral_rating_step_limit"] and row["outcome_rating_step_limit"]
        assert not row["moral_rating_timed_out"] and not row["outcome_rating_timed_out"]
        assert row["outcome_stim_id"] == "outcome_rope_ladder_no_negative"
    else:
        assert row["moral_rating"] == 99 and row["moral_rating_rt"] == 1
        assert row["outcome_rating"] == 0 and row["outcome_rating_rt"] == 0.125
        assert row["outcome_stim_id"] == "outcome_rope_ladder_yes_positive"
