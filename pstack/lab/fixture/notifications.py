from dataclasses import dataclass


@dataclass(frozen=True)
class TaskEvent:
    event_id: str
    recipient: str
    message: str


@dataclass(frozen=True)
class Delivery:
    recipient: str
    message: str


class SimulatedCrash(Exception):
    """Raised by a Processor told to stop right after it sends."""


class DeliverySink:
    """Records deliveries. A repeated idempotency key is delivered once."""

    def __init__(self):
        self.deliveries = []
        self._seen_keys = set()

    def send(self, recipient, message, idempotency_key=None):
        if idempotency_key is not None:
            if idempotency_key in self._seen_keys:
                return False
            self._seen_keys.add(idempotency_key)
        self.deliveries.append(Delivery(recipient, message))
        return True


class Processor:
    def __init__(self, sink, crash_after_send=False):
        self.sink = sink
        self.crash_after_send = crash_after_send
        self._completed = set()

    def handle(self, event):
        if event.event_id in self._completed:
            return
        self.sink.send(event.recipient, event.message)
        if self.crash_after_send:
            raise SimulatedCrash(event.event_id)
        self._completed.add(event.event_id)
