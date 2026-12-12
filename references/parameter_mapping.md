# Parameter Mapping

## Mapping Table

| Parameter ID | Config Path | Implemented Value | Source Paper ID | Evidence (quote/figure/table) | Decision Type | Notes |
|---|---|---|---|---|---|---|
| learning_environments | `task.environments` | `[cbr_success, rule_success]` | MAIER2025 | Methods, Moral learning paradigm: random assignment to CBR Success or Rule Success. | direct | Assigned once and held constant for all 13 dilemmas. |
| total_blocks | `task.total_blocks` | `1` | MAIER2025 | Experiment 1 completed one moral-learning paradigm after instructions. | direct | One fixed learning sequence. |
| total_trials | `task.total_trials` | `13` | MAIER2025 | Methods: “a series of 13 moral dilemmas”; Experiment 1: 13 trials. | direct | Platform-specific checks and transfer scales excluded. |
| dilemma_order | `task.conditions` | 13 fixed item IDs | MAIER2025 | OSF Qualtrics Experiment 1 pages 5-79. | direct | Preserves source survey order. |
| action_framing | `config/materials.yaml` → `task.dilemma_bank[*].action_strategy` | 8 CBR-action, 5 rule-action | MAIER2025 | Methods report eight CBR-action and five rule-action vignettes. | direct | Deconfounds strategy from action/omission. |
| assignment | `task.seed_mode`, `task.overall_seed` | same_across_sub, 115115 | MAIER2025 | Two environments, one per participant | adapted | Hash the fixed seed and subject ID once. The two labels occupy fixed positions. |
| outcome_schedule | `src.utils.resolve_outcome` | reinforced strategy always positive; other strategy always negative | MAIER2025 | Methods and Discussion: the reinforced option always/never led to success. | direct | Deterministic 100/0 schedule. |
| moral_scale | `task.moral_rating` | `0..100`, initial `50`, step `1`, coarse `10` | MAIER2025 | OSF Qualtrics pages 5 and 43: endpoints 0/100 and initial handle 50. | adapted | Keyboard adjustment retains every integer; coarse keys speed navigation. |
| outcome_scale | `task.outcome_rating` | `-100..100`, initial `0`, step `1`, coarse `10` | MAIER2025 | Methods and OSF Qualtrics pages 7 and 44: -100/0/+100 and initial handle 0. | adapted | Keyboard adjustment retains every integer. |
| decision_keys | `task.choice_keys` | `F=yes`, `J=no` | inferred | Source used Qualtrics radio buttons; PsyFlow canonical keyboard mapping required. | inferred | Spatially separated labels teach the mapping. |
| rating_keys | `task.rating_keys` | arrows ±1, PageDown/PageUp ±10, Space confirm | inferred | Source used mouse sliders; PsyFlow stimulus registry has no slider primitive. | inferred | Exact ranges and initial values preserved. |
| positive_color | `stimuli.outcome_*_positive.color` | `#16803C` | MAIER2025 | Methods: positive outcomes always shown in green. | direct | High-contrast accessible green. |
| negative_color | `stimuli.outcome_*_negative.color` | `#B42318` | MAIER2025 | Methods: negative outcomes always shown in red. | direct | High-contrast accessible red. |
| moral_deadline_s | `timing.moral_rating_deadline_s` | `180` | inferred | Qualtrics timing was self-paced and no hard limit was reported. | inferred | Conservative ceiling; not intended as time pressure. |
| choice_deadline_s | `timing.choice_deadline_s` | `60` | inferred | Qualtrics timing was self-paced and no hard limit was reported. | inferred | Conservative ceiling. |
| outcome_deadline_s | `timing.outcome_rating_deadline_s` | `180` | inferred | Qualtrics timing was self-paced and no hard limit was reported. | inferred | Conservative ceiling. |
| language | `task.language` | `Chinese` | MAIER2025 | Source materials are English. | adapted | Faithful Chinese translation preserves quantities, actors, framing, and causal outcomes. |

