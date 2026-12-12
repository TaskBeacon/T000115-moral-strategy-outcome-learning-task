# CHANGELOG

## Unreleased — 2026-12-12

- Preserved the configured seed through enrollment to match the browser assignment. Historical sessions may have used a different seed.
- Added startup checks for the full human order and material coverage, row and summary provenance, and distinct skip, timeout and capture-limit fields.
- Exercised both feedback valences in the four-item sampler and used its seeded RNG for rating targets. Kept the framework's scripted responder for confirmations and first-key choices. Added headless protocol tests.

## [0.1.0] - 2026-08-29

### Added

- Implemented the 13-dilemma Experiment 1 moral-learning sequence from Maier, Cheung, and Lieder (2025).
- Added stable between-participant CBR-success versus rule-success assignment.
- Added exact action-strategy framing, deterministic outcome schedule, 0-100 moral rating, and -100 to +100 outcome rating.
- Added faithful Chinese translations of all scenarios, questions, and 52 contingent outcome narratives from the authors' OSF materials.
- Added human, QA, scripted simulation, and sampler simulation profiles with structured triggers and task-specific responders.
- Added reference, parameter, stimulus, and zero-base paradigm-logic audits.

### Changed

- Kept QA and simulation profiles to two representative dilemmas while preserving both action-strategy framings.

### Fixed

- Registered immutable item IDs with the PsyFlow block and resolved them to item-level plans at runtime.
- Quoted YAML `yes` and `no` mapping keys so they remain strings under YAML 1.1 parsing.
