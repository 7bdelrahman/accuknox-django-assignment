class Rectangle:
    """
    A rectangle you can loop over.

        >>> list(Rectangle(10, 5))
        [{'length': 10}, {'width': 5}]

    The requirement says length and width are ints, so anything else is
    rejected with a clear error instead of failing later.
    """

    def __init__(self, length: int, width: int):
        if not isinstance(length, int) or isinstance(length, bool):
            raise TypeError("length must be an int")
        if not isinstance(width, int) or isinstance(width, bool):
            raise TypeError("width must be an int")
        self.length = length
        self.width = width

    def __iter__(self):
        # __iter__ returns a generator, so a loop gets length first, then width.
        yield {"length": self.length}
        yield {"width": self.width}

    def __repr__(self):
        return f"Rectangle(length={self.length}, width={self.width})"
