import unittest

from notifications import Delivery, DeliverySink, Processor, TaskEvent


class ProcessorTest(unittest.TestCase):
    def test_delivers_event_message_to_recipient(self):
        sink = DeliverySink()
        Processor(sink).handle(TaskEvent("evt-1", "ana", "build finished"))
        self.assertEqual(sink.deliveries, [Delivery("ana", "build finished")])

    def test_repeated_event_in_same_processor_is_delivered_once(self):
        sink = DeliverySink()
        processor = Processor(sink)
        event = TaskEvent("evt-1", "ana", "build finished")
        processor.handle(event)
        processor.handle(event)
        self.assertEqual(sink.deliveries, [Delivery("ana", "build finished")])

    def test_distinct_events_are_each_delivered(self):
        sink = DeliverySink()
        processor = Processor(sink)
        processor.handle(TaskEvent("evt-1", "ana", "build finished"))
        processor.handle(TaskEvent("evt-2", "bo", "review requested"))
        self.assertEqual(
            sink.deliveries,
            [Delivery("ana", "build finished"), Delivery("bo", "review requested")],
        )


class DeliverySinkTest(unittest.TestCase):
    def test_repeated_key_is_delivered_once(self):
        sink = DeliverySink()
        self.assertTrue(sink.send("ana", "hi", idempotency_key="k1"))
        self.assertFalse(sink.send("ana", "hi", idempotency_key="k1"))
        self.assertEqual(sink.deliveries, [Delivery("ana", "hi")])


if __name__ == "__main__":
    unittest.main()
