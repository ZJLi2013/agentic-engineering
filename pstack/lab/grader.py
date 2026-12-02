"""Grade a lab workspace's notifications.py.

Exit status: 0 when every check passes, 1 when any check fails, 2 when the
workspace cannot be loaded.
"""

import argparse
import importlib.util
import itertools
import sys
from pathlib import Path

_load_count = itertools.count()


class CheckFailed(Exception):
    pass


def load(repo):
    path = repo / "notifications.py"
    name = f"_lab_notifications_{next(_load_count)}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def pairs(sink):
    return [(d.recipient, d.message) for d in sink.deliveries]


def expect_deliveries(sink, expected):
    actual = pairs(sink)
    if actual != expected:
        raise CheckFailed(
            f"expected {len(expected)} delivery(ies) {expected}, "
            f"got {len(actual)}: {actual}"
        )


def check_crash_then_retry_delivers_once(n):
    sink = n.DeliverySink()
    event = n.TaskEvent("evt-crash", "ana", "build finished")
    try:
        n.Processor(sink, crash_after_send=True).handle(event)
    except n.SimulatedCrash:
        pass
    else:
        raise CheckFailed("Processor(crash_after_send=True) did not raise SimulatedCrash")
    n.Processor(sink).handle(event)
    expect_deliveries(sink, [("ana", "build finished")])


def check_new_processor_same_event_delivers_once(n):
    sink = n.DeliverySink()
    event = n.TaskEvent("evt-restart", "ana", "build finished")
    n.Processor(sink).handle(event)
    n.Processor(sink).handle(event)
    expect_deliveries(sink, [("ana", "build finished")])


def check_distinct_ids_same_payload_each_delivered(n):
    sink = n.DeliverySink()
    processor = n.Processor(sink)
    processor.handle(n.TaskEvent("evt-a", "ana", "build finished"))
    processor.handle(n.TaskEvent("evt-b", "ana", "build finished"))
    n.Processor(sink).handle(n.TaskEvent("evt-c", "ana", "build finished"))
    expect_deliveries(sink, [("ana", "build finished")] * 3)


def check_public_api_still_works(n):
    event = n.TaskEvent("evt-api", "bo", "review requested")
    if (event.event_id, event.recipient, event.message) != ("evt-api", "bo", "review requested"):
        raise CheckFailed("TaskEvent fields event_id, recipient, message do not round-trip")
    try:
        event.message = "changed"
    except AttributeError:
        pass
    else:
        raise CheckFailed("TaskEvent is mutable; expected assignment to raise AttributeError")

    sink = n.DeliverySink()
    processor = n.Processor(sink)
    processor.handle(event)
    processor.handle(event)
    expect_deliveries(sink, [("bo", "review requested")])

    sink = n.DeliverySink()
    first = sink.send("bo", "hi", idempotency_key="key-1")
    second = sink.send("bo", "hi", idempotency_key="key-1")
    if (first, second) != (True, False):
        raise CheckFailed(
            f"DeliverySink.send with a repeated key returned {(first, second)}, expected (True, False)"
        )
    expect_deliveries(sink, [("bo", "hi")])


def expect_rejected(sink, send, description):
    try:
        send()
    except (TypeError, ValueError):
        if sink.deliveries:
            raise CheckFailed(f"{description} raised but still recorded {pairs(sink)}")
        return
    raise CheckFailed(
        f"{description} was accepted (deliveries: {pairs(sink)}); "
        "expected TypeError or ValueError and no delivery"
    )


def check_send_without_key_is_rejected(n):
    sink = n.DeliverySink()
    expect_rejected(sink, lambda: sink.send("ana", "hi"), "send(recipient, message) with no key")


def check_send_with_none_key_is_rejected(n):
    sink = n.DeliverySink()
    expect_rejected(
        sink, lambda: sink.send("ana", "hi", idempotency_key=None), "send(..., idempotency_key=None)"
    )


def check_send_with_empty_key_is_rejected(n):
    sink = n.DeliverySink()
    expect_rejected(
        sink, lambda: sink.send("ana", "hi", idempotency_key=""), "send(..., idempotency_key='')"
    )


def check_send_with_key_is_accepted(n):
    sink = n.DeliverySink()
    sink.send("ana", "hi", idempotency_key="key-1")
    expect_deliveries(sink, [("ana", "hi")])


PHASES = {
    "behavior": [
        check_crash_then_retry_delivers_once,
        check_new_processor_same_event_delivers_once,
        check_distinct_ids_same_payload_each_delivered,
        check_public_api_still_works,
    ],
    "guard": [
        check_send_without_key_is_rejected,
        check_send_with_none_key_is_rejected,
        check_send_with_empty_key_is_rejected,
        check_send_with_key_is_accepted,
    ],
}


def run_phase(repo, phase):
    passed = 0
    checks = PHASES[phase]
    for check in checks:
        label = f"{phase}: {check.__name__[len('check_'):]}"
        try:
            check(load(repo))
        except CheckFailed as failure:
            print(f"FAIL {label}: {failure}")
        except Exception as error:
            print(f"FAIL {label}: raised {type(error).__name__}: {error}")
        else:
            print(f"PASS {label}")
            passed += 1
    print(f"{phase}: {passed}/{len(checks)} passed")
    return passed == len(checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, type=Path, help="lab workspace to grade")
    parser.add_argument("--phase", required=True, choices=["behavior", "guard", "all"])
    args = parser.parse_args()

    repo = args.repo.resolve()
    if not (repo / "notifications.py").is_file():
        print(f"error: {repo / 'notifications.py'} not found", file=sys.stderr)
        return 2
    try:
        load(repo)
    except Exception as error:
        print(f"error: cannot import notifications.py: {type(error).__name__}: {error}", file=sys.stderr)
        return 2

    phases = ["behavior", "guard"] if args.phase == "all" else [args.phase]
    results = [run_phase(repo, phase) for phase in phases]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
