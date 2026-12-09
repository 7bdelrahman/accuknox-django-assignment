"""Tests for questions 1, 2 and 3. Run with: python manage.py test"""

import threading
import time

from django.db import transaction
from django.test import SimpleTestCase, TransactionTestCase

from . import signals
from .models import Book


class Question1SynchronousTest(SimpleTestCase):
    def test_sender_waits_for_the_receiver(self):
        signals.events.clear()
        signals.ping.connect(signals.slow_receiver, weak=False, dispatch_uid="test-q1")
        try:
            signals.events.append({"step": "before-send", "thread": threading.get_ident()})
            started = time.perf_counter()
            signals.ping.send(sender=self)
            elapsed = time.perf_counter() - started
            signals.events.append({"step": "after-send", "thread": threading.get_ident()})
        finally:
            signals.ping.disconnect(dispatch_uid="test-q1")

        order = [event["step"] for event in signals.events]
        self.assertGreaterEqual(elapsed, 0.9)
        self.assertEqual(
            order, ["before-send", "receiver-start", "receiver-end", "after-send"]
        )


class Question2SameThreadTest(SimpleTestCase):
    def test_receiver_uses_the_callers_thread(self):
        signals.events.clear()
        signals.ping.connect(signals.slow_receiver, weak=False, dispatch_uid="test-q2")
        try:
            caller_thread = threading.get_ident()
            signals.ping.send(sender=self)
            self.assertEqual(signals.events[0]["thread"], caller_thread)

            other = {}

            def worker():
                other["caller"] = threading.get_ident()
                signals.events.clear()
                signals.ping.send(sender=worker)
                other["receiver"] = signals.events[0]["thread"]

            thread = threading.Thread(target=worker)
            thread.start()
            thread.join()
        finally:
            signals.ping.disconnect(dispatch_uid="test-q2")

        self.assertEqual(other["receiver"], other["caller"])
        self.assertNotEqual(other["caller"], caller_thread)


class Question3SameTransactionTest(TransactionTestCase):
    def tearDown(self):
        Book.objects.filter(title__startswith="Q3 test").delete()

    def test_receiver_error_rolls_back_the_callers_insert(self):
        signals.events.clear()
        signals.post_save.connect(
            signals.receiver_that_raises, sender=Book, weak=False, dispatch_uid="test-q3"
        )
        try:
            rows_before = Book.objects.count()
            with self.assertRaises(RuntimeError):
                with transaction.atomic():
                    Book.objects.create(title="Q3 test inside atomic")
            self.assertEqual(Book.objects.count(), rows_before)
            self.assertTrue(signals.events[0]["row_visible_inside_receiver"])
            self.assertTrue(signals.events[0]["in_atomic_block"])

            # Control: without a transaction the row survives the receiver's error.
            with self.assertRaises(RuntimeError):
                Book.objects.create(title="Q3 test no atomic")
            self.assertEqual(Book.objects.count(), rows_before + 1)
        finally:
            signals.post_save.disconnect(sender=Book, dispatch_uid="test-q3")
