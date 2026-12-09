"""
Run this to see all three proofs printed in the terminal:

    python manage.py prove_signals
"""

import json

from django.core.management.base import BaseCommand

from signals_demo import checks


class Command(BaseCommand):
    help = "Run the three Django signals proofs and print the evidence."

    def handle(self, *args, **options):
        results = checks.run_all()
        for number, result in enumerate(results, start=1):
            self.stdout.write("=" * 70)
            self.stdout.write(f"QUESTION {number}: {result['question']}")
            self.stdout.write(f"ANSWER: {result['answer']}")
            self.stdout.write("EVIDENCE:")
            for key, value in result.items():
                if key in {"question", "answer", "why"}:
                    continue
                self.stdout.write(f"  {key}: {value}")
            self.stdout.write(f"WHY THIS PROVES IT: {result['why']}")
            verdict = "PASS" if result["passed"] else "FAIL"
            self.stdout.write(f"RESULT: {verdict}")
        self.stdout.write("=" * 70)
        if all(result["passed"] for result in results):
            self.stdout.write(self.style.SUCCESS("All three proofs passed."))
        else:
            self.stdout.write(self.style.ERROR(json.dumps(results, indent=2)))
            raise SystemExit(1)
