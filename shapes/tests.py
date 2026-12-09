from django.test import SimpleTestCase

from .rectangle import Rectangle


class RectangleTest(SimpleTestCase):
    def test_iteration_gives_length_then_width(self):
        self.assertEqual(list(Rectangle(10, 5)), [{"length": 10}, {"width": 5}])

    def test_works_in_a_for_loop(self):
        seen = []
        for item in Rectangle(3, 7):
            seen.append(item)
        self.assertEqual(seen, [{"length": 3}, {"width": 7}])

    def test_can_be_iterated_more_than_once(self):
        rectangle = Rectangle(2, 4)
        self.assertEqual(list(rectangle), list(rectangle))

    def test_stores_its_own_values(self):
        rectangle = Rectangle(8, 9)
        self.assertEqual(rectangle.length, 8)
        self.assertEqual(rectangle.width, 9)

    def test_rejects_non_integers(self):
        with self.assertRaises(TypeError):
            Rectangle("8", 9)
