# docs/

## Purpose

Durable conclusions from the 5070 benchmark: winning engine/model configurations, exact launch recipes, and the measured throughput that justifies each choice. This is the report-facing documentation, separate from raw evidence in `runs/`.

## Ownership

`docs/` locally. Engine configs and measured numbers live in `runs/`; this folder interprets them, never rewrites them.

## Local Contracts

- Every recommendation must name the engine, model, quant, context, launch command and measured median tok/s
- Every recommendation must link to the session folder that contains the evidence
- Distinguish throughput winners from quality winners; quality was not evaluated in this project
- Mark any engine that was attempted but blocked as blocked, not as a configuration

## Work Guidance

- Prefer a single reproducible recipe per engine over a list of variants
- When a new session produces better numbers, add a new section here rather than editing an older conclusion

## Verification

- Numbers quoted here must match `runs/<session>/results/summary.md`
- Every quoted config must have a matching config or launch command recorded in `runs/<session>/configs/` or the engine log

## Child DOX Index

None.
