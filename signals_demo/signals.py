"""
The signal receivers used by the three proofs.

Idea: a receiver writes down what it sees (thread id, time, database state)
and the code that sent the signal writes down what *it* sees. Then we compare
the two notes. That comparison is the proof.
"""

import threading
import time

from django.db import connection
from django.db.models.signals import post_save
from django.dispatch import Signal

from .models import Book

# A custom signal. Sending it is just a normal Python function call, so it is
# easy to time.
ping = Signal()

# Shared notebook. Both the sender and the receivers append to it.
events = []


def slow_receiver(sender, **kwargs):
    """Used by Q1 and Q2. Writes down its thread, waits 1 second, writes again."""
    events.append({"step": "receiver-start", "thread": threading.get_ident()})
    time.sleep(1)
    events.append({"step": "receiver-end", "thread": threading.get_ident()})


def receiver_that_raises(sender, instance, **kwargs):
    """Used by Q3. Looks at the database, writes it down, then blows up."""
    events.append(
        {
            "step": "receiver",
            "thread": threading.get_ident(),
            # Can the receiver see the row the caller just created?
            "row_visible_inside_receiver": Book.objects.filter(pk=instance.pk).exists(),
            # Are we inside a transaction right now?
            "in_atomic_block": connection.in_atomic_block,
        }
    )
    raise RuntimeError("boom from the receiver")
