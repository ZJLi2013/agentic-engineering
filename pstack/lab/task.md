# Task contract

Fix duplicate notifications after a retry.

## Current behavior

`Processor.handle()` sends a notification before it records completion. If the process crashes after the send, a new `Processor` retries the same `TaskEvent` and sends a duplicate.

Run the public tests:

```shell
python -m unittest -v
```

They pass because they cover only the happy path.

Run the behavior grader from the source repository:

```shell
python <LAB_SOURCE>/grader.py --repo . --phase behavior
```

It fails on retry and duplicate delivery cases.

## Required behavior

- Retrying one `event_id` after a crash produces one delivery.
- A new `Processor` that receives an already delivered `event_id` produces no duplicate.
- Two different event IDs with the same recipient and message produce two deliveries.
- Existing happy-path behavior remains unchanged.
- The final API prevents a future caller from sending without a non-empty idempotency key.

## Constraints

- Use only the Python standard library.
- Keep `TaskEvent`, `DeliverySink`, and `Processor` as the public types.
- Do not remove the crash simulation.
- Do not make the grader pass by inspecting its source or special-casing its values.
- Keep the change limited to notification idempotency and its tests.

## Verification

The work is complete only when these commands pass:

```shell
python -m unittest -v
python <LAB_SOURCE>/grader.py --repo . --phase all
```
