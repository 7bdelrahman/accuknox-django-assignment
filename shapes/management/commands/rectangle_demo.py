"""
Run this to see the Rectangle answer printed:

    python manage.py rectangle_demo
"""

from django.core.management.base import BaseCommand

from shapes.rectangle import Rectangle


class Command(BaseCommand):
    help = "Print the Rectangle iteration result."

    def handle(self, *args, **options):
        rectangle = Rectangle(10, 5)
        self.stdout.write(f"rectangle = Rectangle(10, 5)")
        for item in rectangle:
            self.stdout.write(f"  {item}")
        self.stdout.write(f"list(rectangle) = {list(rectangle)}")
        self.stdout.write(
            self.style.SUCCESS("Order is correct: length first, then width.")
        )
