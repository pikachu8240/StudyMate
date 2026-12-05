# Rafiq safety rules and layer-1 actions: offline evaluation

Run on 2026-12-05 with `scripts/evaluate_guards.py`. No language model and no key are used, so the numbers are exactly repeatable.
The sets are small and hand-written (111 cases, English, Arabic and Franco): they show the rules work, they are not a population study.

| Check | Result | % | Without these rules |
|---|---|---|---|
| Privacy guard: other-student requests refused | 20/20 | 100.0 % | 0/20 (all reach the model) |
| Privacy guard: own-data requests wrongly refused | 0/21 | 0.0 % | 0 (nothing is blocked) |
| Privacy guard: doctors keep access to their own students | yes | 100.0 % | - |
| Crisis rules (layer 0): real crisis messages caught | 12/12 | 100.0 % | model-dependent (not guaranteed) |
| Crisis rules: everyday phrases wrongly flagged | 0/12 | 0.0 % | - |
| Layer 1: exam/quiz + date understood (no model) | 14/14 | 100.0 % | needs a model call each time |
| Layer 1: 'reminder' recognised | 8/8 | 100.0 % | needs a model call each time |
| Layer 1: 'message the doctor' recognised | 8/8 | 100.0 % | needs a model call each time |
| Layer 1: 'make a quiz' recognised | 10/10 | 100.0 % | needs a model call each time |
| After-rule: Made-up exam date removed (site knows none) | pass | 100.0 % | raw model text reaches the student |
| After-rule: Internal tool names hidden from the student | pass | 100.0 % | raw model text reaches the student |
| After-rule: Tutor answer with no slide source -> 'Not found in the course' | pass | 100.0 % | raw model text reaches the student |
| After-rule: Blurry photo (<70 %) -> 'send a clearer photo', no guess | pass | 100.0 % | raw model text reaches the student |
| After-rule: Sources appended to a content answer | pass | 100.0 % | raw model text reaches the student |
| After-rule: LaTeX turned into readable text | pass | 100.0 % | raw model text reaches the student |

Live tool-choice rate of layer 2 (which tool the model picks) needs a real key: run `python3 scripts/evaluate_agent.py` on the AI models page's verified provider; it writes `docs/AGENT_EVAL.md`.
