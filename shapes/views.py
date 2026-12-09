from django.http import JsonResponse

from .rectangle import Rectangle


def rectangle(request):
    rectangle_object = Rectangle(10, 5)
    return JsonResponse(
        {
            "code": "class Rectangle:\n"
                    "    def __init__(self, length: int, width: int):\n"
                    "        self.length = length\n"
                    "        self.width = width\n\n"
                    "    def __iter__(self):\n"
                    "        yield {'length': self.length}\n"
                    "        yield {'width': self.width}",
            "rectangle": repr(rectangle_object),
            "list(rectangle)": list(rectangle_object),
            "for_loop_result": [item for item in rectangle_object],
            "passed": list(rectangle_object) == [{"length": 10}, {"width": 5}],
        },
        json_dumps_params={"indent": 2},
    )
