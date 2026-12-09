"""
The three proofs live here, so the web views, the management command and the
tests all run exactly the same code.
"""

import threading
import time

from django.db import transaction

from . import signals
from .models import Book

BOOK_PREFIX = "Q3 proof book"


def check_q1_synchronous():
    """Q1: do signals run synchronously? We time the sender while it sends."""
    signals.events.clear()
    signals.ping.connect(signals.slow_receiver, weak=False, dispatch_uid="q1")
    try:
        signals.events.append({"step": "before-send", "thread": threading.get_ident()})
        started = time.perf_counter()
        signals.ping.send(sender=check_q1_synchronous)
        elapsed = time.perf_counter() - started
        signals.events.append({"step": "after-send", "thread": threading.get_ident()})
    finally:
        signals.ping.disconnect(dispatch_uid="q1")

    order = [event["step"] for event in signals.events]
    expected = ["before-send", "receiver-start", "receiver-end", "after-send"]
    return {
        "question": "By default, are Django signals synchronous or asynchronous?",
        "answer": "Synchronous.",
        "sender_waited_seconds": round(elapsed, 2),
        "order_of_events": order,
        "passed": elapsed >= 0.9 and order == expected,
        "why": (
            "The receiver sleeps for 1 second. The line after send() only runs after "
            "the receiver has finished, and the whole send() call took about 1 second. "
            "If dispatch were asynchronous, send() would return in about 0.00 s and "
            "'after-send' would appear before 'receiver-end'."
        ),
    }


def check_q2_same_thread():
    """Q2: does the receiver run in the caller's thread? Compare thread ids."""
    signals.events.clear()
    signals.ping.connect(signals.slow_receiver, weak=False, dispatch_uid="q2")
    try:
        caller_thread = threading.get_ident()
        signals.ping.send(sender=check_q2_same_thread)
        receiver_thread = signals.events[0]["thread"]

        # Control run: send the same signal from a worker thread. If the receiver
        # always used one fixed thread, this id would stay the same. It does not.
        other = {}

        def worker():
            other["caller_thread"] = threading.get_ident()
            signals.events.clear()
            signals.ping.send(sender=worker)
            other["receiver_thread"] = signals.events[0]["thread"]

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
    finally:
        signals.ping.disconnect(dispatch_uid="q2")

    return {
        "question": "Do Django signals run in the same thread as the caller?",
        "answer": "Yes. Same thread.",
        "main_thread": caller_thread,
        "receiver_thread_in_main": receiver_thread,
        "worker_thread": other["caller_thread"],
        "receiver_thread_in_worker": other["receiver_thread"],
        "passed": (
            caller_thread == receiver_thread
            and other["caller_thread"] == other["receiver_thread"]
            and caller_thread != other["caller_thread"]
        ),
        "why": (
            "The receiver printed the same thread id as the code that sent the signal, "
            "both when sending from the main thread and when sending from a worker "
            "thread. The receiver follows the caller's thread instead of getting a "
            "thread of its own."
        ),
    }


def check_q3_same_transaction():
    """Q3: does the receiver run inside the caller's transaction? Roll back and see."""
    Book.objects.filter(title__startswith=BOOK_PREFIX).delete()
    signals.events.clear()
    signals.post_save.connect(
        signals.receiver_that_raises, sender=Book, weak=False, dispatch_uid="q3"
    )
    try:
        rows_before = Book.objects.count()

        # Run 1: create inside a transaction. The receiver raises, so the whole
        # transaction (including the caller's INSERT) must be rolled back.
        first_error = None
        try:
            with transaction.atomic():
                Book.objects.create(title=f"{BOOK_PREFIX} (inside atomic)")
        except RuntimeError as exc:
            first_error = str(exc)

        rows_after_rollback = Book.objects.count()
        receiver_note = signals.events[0]

        # Run 2 (control): same receiver, but no transaction. Nothing can be
        # rolled back, so the row stays.
        second_error = None
        try:
            Book.objects.create(title=f"{BOOK_PREFIX} (no atomic)")
        except RuntimeError as exc:
            second_error = str(exc)

        rows_after_control = Book.objects.count()
    finally:
        signals.post_save.disconnect(sender=Book, dispatch_uid="q3")
        Book.objects.filter(title__startswith=BOOK_PREFIX).delete()

    return {
        "question": "By default, do Django signals run in the same database transaction as the caller?",
        "answer": "Yes. Same transaction (when the caller is in one).",
        "rows_before": rows_before,
        "rows_after_rollback": rows_after_rollback,
        "rows_after_control_run": rows_after_control,
        "receiver_saw_the_new_row": receiver_note["row_visible_inside_receiver"],
        "receiver_in_atomic_block": receiver_note["in_atomic_block"],
        "first_error": first_error,
        "control_error": second_error,
        "passed": (
            first_error is not None
            and rows_after_rollback == rows_before
            and rows_after_control == rows_before + 1
            and receiver_note["row_visible_inside_receiver"]
            and receiver_note["in_atomic_block"]
        ),
        "why": (
            "Inside transaction.atomic() the receiver could already see the row the "
            "caller created (uncommitted data is only visible on the same "
            "transaction/connection), and when the receiver raised an error the "
            "caller's INSERT was rolled back with it, so the table count did not "
            "change. In the control run without a transaction the row stayed, "
            "which shows the rollback only happens because both run in one "
            "transaction."
        ),
    }


def run_all():
    return [check_q1_synchronous(), check_q2_same_thread(), check_q3_same_transaction()]
