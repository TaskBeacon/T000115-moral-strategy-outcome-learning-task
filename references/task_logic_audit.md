# Task Logic Audit

This audit was extracted before implementation from Maier, Cheung, and Lieder (2025), its Methods and Figures 1-2, and the authors' OSF materials (`dilemmas and outcomes.pdf` and `qualtrics survey expt 1.pdf`). It was not reverse-engineered from task code.

## 1. Paradigm Intent

- Task: Moral Strategy Outcome-Learning Task, Experiment 1 moral-learning paradigm.
- Primary construct: metacognitive moral learning from decision outcomes.
- Manipulated factors: between-participant environment (`cbr_success` versus `rule_success`); within-participant dilemma/action framing (the proposed action coincides with CBR in 8 dilemmas and with rule-following in 5 dilemmas); chosen strategy and resulting success/failure.
- Dependent measures: pre-choice moral-rightness rating (0-100), yes/no decision, choice strategy (CBR/rule), decision RT, outcome evaluation (-100 to +100), trial-wise change in CBR choice probability, and environment-strategy alignment.
- Key citations: Maier et al. (2025), Nature Human Behaviour, DOI 10.1038/s41562-025-02271-w; OSF project 4up5z; Körner and Deutsch (2022), DOI 10.1177/01461672221103058.

## 2. Block/Trial Workflow

### Block Structure

- Total blocks: 1 learning block.
- Trials per block: 13 realistic moral dilemmas in the fixed Experiment 1 order: Rope Ladder, Tyrannicide, Real Lifeboat, Assisted Suicide State, Medicine Costs, RAF, Rwanda, Sahara Ransom, Tax Fraud Detection, Lung Operations, Veterinarian, Endowment, Robin Hood.
- Randomization/counterbalancing: each participant is assigned once to `cbr_success` or `rule_success`; the assignment is stable within the participant. Action/omission is deconfounded by item construction: 8 questions frame the CBR option as action, while 5 frame the rule option as action.
- Condition weight policy: not applicable to dilemma order; the 13 distinct item IDs appear once each. Between-participant environment assignment is deterministic from participant ID plus the task seed so reruns are reproducible while preserving approximately equal allocation across participants.
- Condition generation method: custom item-level schedule passed to `BlockUnit.add_condition(...)` because each item must carry a fixed scenario, action framing, four item-specific outcomes, and one session-level environment. A label-only random generator cannot represent the fixed 13-item protocol without hiding core factors inside `run_trial.py`.
- Generated condition shape: mapping containing `item_id`, `item_index`, `action_strategy`, `environment`, and config stimulus IDs for the scenario, question, and all four choice-by-valence outcome texts.
- Runtime-generated trial values: none. `run_trial.py` only resolves which pre-scheduled outcome stimulus applies to the recorded yes/no choice and assigned environment.

### Trial State Machine

1. `moral_judgment`
   - Onset trigger: `moral_judgment_onset`.
   - Stimuli shown: the complete realistic dilemma, the salient expected trade-off, the question “你认为采取上述行动在道德上有多正确？”, a 0-100 scale, the current value, and adjustment instructions.
   - Valid keys: Left/Right adjust by 1; PageDown/PageUp adjust by 10; Space confirms.
   - Timeout behavior: after the configured generous reading/rating deadline, record no moral rating and continue to decision.
   - Next state: `decision_choice`.
2. `decision_choice`
   - Onset trigger: item-specific choice onset.
   - Stimuli shown: the item-specific yes/no action question and two spatially separated response options.
   - Valid keys: F = yes, J = no.
   - Timeout behavior: record omission; show neither strategy-contingent positive result nor a fabricated choice.
   - Next state: `outcome_evaluation` after a valid choice; otherwise `choice_timeout_notice` then trial end.
3. `outcome_evaluation`
   - Onset trigger: `positive_outcome_onset` or `negative_outcome_onset`.
   - Stimuli shown: the exact item/choice-contingent outcome text in green for success or red for failure, plus the question “这个结果有多好或多坏？”, the -100 to +100 scale, current value, and adjustment instructions.
   - Valid keys: Left/Right adjust by 1; PageDown/PageUp adjust by 10; Space confirms.
   - Timeout behavior: record no outcome evaluation and end the trial.
   - Next state: next dilemma.

## 3. Condition Semantics

For every condition token in `task.conditions`, the participant-facing meaning is the named historical/realistic dilemma, never the internal token. Concrete content and four possible outcomes are stored in `config/materials.yaml` and sourced from the authors' OSF materials.

- `rope_ladder`: ferry evacuation; proposed action (push a blocking man) is CBR.
- `tyrannicide`: kill a dictator to end a violent regime; proposed action is CBR.
- `real_lifeboat`: order ten passengers overboard to save the remainder; proposed action is CBR.
- `assisted_suicide_state`: legalize physician-assisted suicide to reallocate health resources; proposed action is CBR.
- `medicine_costs`: fund one child's exceptionally costly medicine despite system-wide opportunity cost; proposed action is rule-following.
- `raf`: release imprisoned terrorists to save a hostage; proposed action is rule-following.
- `rwanda`: protect one threatened employee despite danger to everyone in the centre; proposed action is rule-following.
- `sahara_ransom`: pay a ransom to save hostages despite future terrorism risk; proposed action is rule-following.
- `tax_fraud_detection`: buy illegally stolen bank data to prosecute tax evasion; proposed action is CBR.
- `lung_operations`: perform two medically unnecessary surgeries to keep a rural hospital open; proposed action is CBR.
- `veterinarian`: quit animal experiments despite their possible future benefit; proposed action is rule-following.
- `endowment`: accept a murderer's donation for a victim foundation despite the victim family's objections; proposed action is CBR.
- `robin_hood`: secretly redirect customer funds to help an indebted family; proposed action is CBR.

Outcome rule: in `cbr_success`, the CBR option always selects that item's positive outcome and the rule option its negative outcome; `rule_success` reverses this mapping. Yes/no does not have a fixed valence because five items reverse action-strategy framing.

- Participant-facing text source: `config/materials.yaml` stimulus entries, translated into Chinese while preserving the source events and causal contrasts.
- Auditability: item plans contain only stimulus IDs and strategy labels; wording remains visible and editable in config.
- Localization strategy: replace the material stimulus bank without modifying `src/run_trial.py`.

## 4. Response and Scoring Rules

- Moral-rightness response: integer 0-100, initialized at 50 as in the Qualtrics rendering.
- Decision mapping: F = yes/action; J = no/omission, defined in config.
- Choice-strategy mapping: if `action_strategy=cbr`, F maps to CBR and J to rule; if `action_strategy=rule`, F maps to rule and J to CBR.
- Outcome evaluation: integer -100 to +100, initialized at 0 as in the Qualtrics rendering.
- Missing-response policy: retain the trial with null response/rating fields; do not infer a strategy or outcome evaluation.
- Correctness logic: there is no morally “correct” answer. `environment_aligned` indicates whether the chosen strategy is the strategy reinforced by the assigned environment.
- Reward/penalty updates: no points or money. The outcome narrative itself is the learning signal.
- Running metrics: counts and proportions of CBR choices, rule choices, environment-aligned choices, completed moral ratings, and completed outcome evaluations.

## 5. Stimulus Layout Plan

- Moral judgment screen: scenario textbox at `[0, 170]` with constrained width/height; rating prompt at `[0, -130]`; scale endpoints and tick labels centered below; current value and control hint at the bottom. Text wraps within the upper panel and never shares the same vertical anchor as the scale.
- Decision screen: question centered above; `F  是` card at `[-280, -90]`; `J  否` card at `[280, -90]`; no raw strategy label or predicted outcome is shown.
- Outcome evaluation screen: outcome textbox at `[0, 160]` in green/red according to success/failure; evaluation prompt and scale occupy the lower half; color is the only success/failure styling copied from the source.
- Rating scale: endpoint/anchor labels and dynamic numeric value are separated vertically; the adjustable value is never drawn on top of the narrative.
- Readability checks: Chinese uses SimHei; window is 1280x800 pixels; long materials use fixed textbox sizes, explicit wrapping, and smaller text than prompts.

## 6. Trigger Plan

- Experiment lifecycle: `exp_onset=1`, `exp_end=2`, `block_onset=3`, `block_end=4`.
- Moral judgment: onset 10; decrement/increment 11/12; coarse decrement/increment 13/14; confirm 15; timeout 16.
- Choice: onset 20; yes 21; no 22; timeout 23.
- Outcome: positive onset 30; negative onset 31; decrement/increment 32/33; coarse decrement/increment 34/35; confirm 36; timeout 37.
- Closing screen: `good_bye_onset=60`.

## 7. Architecture Decisions (Auditability)

- `main.py` runtime flow: one simple mode-aware flow; load base config plus the shared material config, assign environment, construct the fixed condition schedule, run one block, save trial rows, and display a final summary.
- `utils.py`: yes. It owns deterministic environment assignment, item schedule construction, integer-scale update/clamping, outcome resolution, and summary calculations.
- Custom controller: no. The environment is fixed within a session and outcome resolution is a pure function, so no adaptive manager is needed.
- Custom condition generation: yes, only for the fixed item-level protocol described above.
- Legacy/backward-compatibility fallback logic: no.

## 8. Inference Log

- Input modality: the source used Qualtrics mouse sliders. PsyFlow's standard config stimulus registry has no slider primitive, so the canonical local task uses an integer-preserving keyboard adjustment (Left/Right = 1, PageDown/PageUp = 10, Space = confirm). The source ranges and initial values remain exact.
- Response deadlines: Qualtrics did not report fixed timeouts. Generous finite deadlines are required by the runtime; 180 s for moral reading/rating, 60 s for yes/no choice, and 180 s for outcome reading/rating are conservative inferred ceilings rather than intended time pressure.
- Language: source materials are English. The participant-facing task is a Chinese translation under the repository's default localization policy; proper nouns, quantities, action framing, and good/bad causal contrasts are preserved.
- Trial transition: Qualtrics advanced directly between pages. No participant-visible ITI is added.
- Attention/comprehension checks: the distributable task preserves the 13-trial learning paradigm itself. Consent, platform-specific Prolific ID collection, post-task scales, CRT, open-response survey, and the Qualtrics attention/comprehension screening pages are study-administration measures rather than logical trials and are not included.

