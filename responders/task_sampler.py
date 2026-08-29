from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from psyflow.sim.contracts import Action, Feedback, Observation, SessionInfo


@dataclass
class ScriptedResponder:
    rt_s: float = 0.05

    def start_session(self, session: SessionInfo, rng: Any) -> None:
        return None

    def on_feedback(self, feedback: Feedback) -> None:
        return None

    def end_session(self) -> None:
        return None

    def act(self, observation: Observation) -> Action:
        valid = [str(key) for key in observation.valid_keys]
        if not valid:
            return Action(key=None, rt_s=None)
        if "space" in valid:
            return Action(key="space", rt_s=self.rt_s)
        if "f" in valid:
            return Action(key="f", rt_s=self.rt_s)
        return Action(key=valid[0], rt_s=self.rt_s)


@dataclass
class TaskSamplerResponder:
    rt_s: float = 0.05
    _rng: Any = field(default=None, init=False, repr=False)
    _targets: dict[str, int] = field(default_factory=dict, init=False, repr=False)

    def start_session(self, session: SessionInfo, rng: Any) -> None:
        self._rng = rng

    def on_feedback(self, feedback: Feedback) -> None:
        return None

    def end_session(self) -> None:
        self._rng = None
        self._targets.clear()

    def _target(self, observation: Observation, rating_kind: str) -> int:
        cache_key = f"{observation.trial_id}:{rating_kind}"
        if cache_key not in self._targets:
            if rating_kind == "moral_judgment":
                values = [30, 70]
            else:
                values = [-60, 60]
            draw = int(self._rng.integers(0, len(values))) if hasattr(self._rng, "integers") else 0
            self._targets[cache_key] = values[draw]
        return self._targets[cache_key]

    def act(self, observation: Observation) -> Action:
        valid = [str(key) for key in observation.valid_keys]
        if not valid:
            return Action(key=None, rt_s=None)
        factors = dict(observation.task_factors or {})
        stage = str(factors.get("stage", ""))
        if stage == "decision_choice":
            try:
                trial_number = int(observation.trial_id)
            except (TypeError, ValueError):
                trial_number = 1
            key = "f" if trial_number % 2 else "j"
            return Action(key=key if key in valid else valid[0], rt_s=self.rt_s)
        if stage in {"moral_judgment", "outcome_evaluation"}:
            current = int(factors.get("current_value", 0))
            target = self._target(observation, stage)
            difference = target - current
            if difference >= 10 and "pageup" in valid:
                key = "pageup"
            elif difference <= -10 and "pagedown" in valid:
                key = "pagedown"
            elif difference > 0 and "right" in valid:
                key = "right"
            elif difference < 0 and "left" in valid:
                key = "left"
            else:
                key = "space" if "space" in valid else valid[0]
            return Action(key=key, rt_s=self.rt_s, meta={"target_rating": target})
        return Action(key="space" if "space" in valid else valid[0], rt_s=self.rt_s)

