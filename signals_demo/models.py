from django.db import models


class Book(models.Model):
    """A tiny model used by question 3 to prove the transaction answer."""

    title = models.CharField(max_length=200)

    def __str__(self):
        return self.title
