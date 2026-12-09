# AccuKnox Django Trainee assignment

A small Django project that answers the assignment questions and **proves** each
answer with code you can run. Every answer has three layers:

1. a short explanation,
2. a code snippet,
3. real output from this machine, plus a page you can open in the browser.

## Answers at a glance

| # | Question | Answer |
|---|----------|--------|
| 1 | Are Django signals synchronous or asynchronous by default? | **Synchronous.** The sender blocks until every receiver returns. |
| 2 | Do signals run in the same thread as the caller? | **Yes.** Same thread, same thread id. |
| 3 | Do signals run in the same database transaction as the caller? | **Yes.** A receiver error rolls back the caller's write. |
| 4 | Rectangle class | `__iter__` yields `{'length': L}` then `{'width': W}`. |

## How to run it

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate

python manage.py prove_signals  # runs the three proofs in the terminal
python manage.py test           # 8 tests, all of them about the answers
python manage.py rectangle_demo # the Rectangle answer

python manage.py runserver      # then open http://127.0.0.1:8000/
```

Pages: `/` (index) `/q1/` `/q2/` `/q3/` `/rectangle/`. Each one runs the proof
and shows the numbers as JSON.

## Project layout

```
accuknox_assignment/     project settings and root URLs
signals_demo/            questions 1, 2, 3
  models.py              Book, the model question 3 writes to
  signals.py             the receivers (what each one writes down)
  checks.py              the three proofs (shared by views, command and tests)
  tests.py               tests for the three answers
  management/commands/prove_signals.py
shapes/                  the Rectangle question
  rectangle.py           the class
  tests.py
```

The trick is the same in all three proofs: the receiver writes down what it sees
(thread id, time, database state) and the caller writes down what *it* sees.
Comparing the two notes is the proof.

---

## Question 1 - synchronous or asynchronous?

**Answer: synchronous.** `Signal.send()` walks through the receivers and calls
them one by one, like a normal Python function call. The line after `send()` does
not run until every receiver has returned.

The receiver (from `signals_demo/signals.py`):

```python
def slow_receiver(sender, **kwargs):
    events.append({"step": "receiver-start", "thread": threading.get_ident()})
    time.sleep(1)                                   # pretend it is slow work
    events.append({"step": "receiver-end", "thread": threading.get_ident()})
```

The caller (from `signals_demo/checks.py`):

```python
signals.ping.connect(signals.slow_receiver, weak=False, dispatch_uid="q1")
signals.events.append({"step": "before-send"})
started = time.perf_counter()
signals.ping.send(sender=check_q1_synchronous)
elapsed = time.perf_counter() - started
signals.events.append({"step": "after-send"})
```

Real output:

```
sender_waited_seconds: 1.0
order_of_events: ['before-send', 'receiver-start', 'receiver-end', 'after-send']
RESULT: PASS
```

**Why this is conclusive:** the receiver sleeps for one full second, the sender
waited 1.0 second, and `after-send` comes last. If dispatch were asynchronous the
sender would have returned in about 0.00 s and `after-send` would be printed
before `receiver-end`.

Small note for the interview: Django 5 also lets you write `async def` receivers.
Even then, `send()` waits for them (it wraps them with `async_to_sync`), and
Django has a separate `asend()` if you really want to await the dispatch.

## Question 2 - same thread as the caller?

**Answer: yes.** Signals are plain function calls, so the receiver runs in
whatever thread called `send()`. No new thread is created.

```python
caller_thread = threading.get_ident()
signals.ping.send(sender=check_q2_same_thread)
receiver_thread = signals.events[0]["thread"]

# Control run: send the same signal from a worker thread.
thread = threading.Thread(target=worker)   # inside worker: send and record ids
thread.start(); thread.join()
```

Real output:

```
main_thread: 140601183756736
receiver_thread_in_main: 140601183756736      <- same as the caller
worker_thread: 140601148851776
receiver_thread_in_worker: 140601148851776    <- same as the worker
RESULT: PASS
```

**Why this is conclusive:** the receiver's thread id is exactly the caller's, and
when the caller changes (main thread vs worker thread) the receiver's id changes
with it. A receiver running on its own thread would keep one fixed id.

## Question 3 - same database transaction as the caller?

**Answer: yes** (when the caller is inside a transaction). The signal is sent in
the middle of the caller's code, on the same connection, so the receiver sees the
caller's uncommitted data and a receiver error rolls the caller's write back.

The receiver (from `signals_demo/signals.py`):

```python
def receiver_that_raises(sender, instance, **kwargs):
    events.append({
        "row_visible_inside_receiver": Book.objects.filter(pk=instance.pk).exists(),
        "in_atomic_block": connection.in_atomic_block,
    })
    raise RuntimeError("boom from the receiver")
```

The caller (from `signals_demo/checks.py`):

```python
rows_before = Book.objects.count()
with transaction.atomic():
    Book.objects.create(title="...")     # post_save receiver raises here
rows_after = Book.objects.count()        # unchanged -> the INSERT was rolled back
```

Real output:

```
rows_before: 0
rows_after_rollback: 0                 <- caller's INSERT was rolled back
rows_after_control_run: 1              <- without a transaction the row stays
receiver_saw_the_new_row: True         <- receiver saw uncommitted data
receiver_in_atomic_block: True
RESULT: PASS
```

**Why this is conclusive:** two facts together. The receiver could already see
the row that was not committed yet (that only works inside the same transaction
and connection), and when the receiver raised, the caller's `INSERT` disappeared
with it. The control run does the same thing without a transaction and the row
stays, which shows the rollback happens because both are in one transaction, not
because of something else.

## Question 4 - the Rectangle class

`shapes/rectangle.py`:

```python
class Rectangle:
    def __init__(self, length: int, width: int):
        if not isinstance(length, int) or isinstance(length, bool):
            raise TypeError("length must be an int")
        if not isinstance(width, int) or isinstance(width, bool):
            raise TypeError("width must be an int")
        self.length = length
        self.width = width

    def __iter__(self):
        yield {"length": self.length}
        yield {"width": self.width}
```

```python
>>> list(Rectangle(10, 5))
[{'length': 10}, {'width': 5}]
```

`__iter__` is a generator, so each loop step gives one dict, length first and
width second. Because it is a generator, the object can be iterated again later.

## Tests

```
python manage.py test
Ran 8 tests in 3.014s
OK
```

Five tests for `Rectangle` and one per signals question (the question 3 test uses
`TransactionTestCase` so real commits and rollbacks are tested, not a test
transaction wrapping everything).
