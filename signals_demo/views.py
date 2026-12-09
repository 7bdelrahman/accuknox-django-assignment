from django.http import JsonResponse
from django.shortcuts import render

from . import checks


def index(request):
    return render(request, "signals_demo/index.html")


def _json(payload):
    # indent makes it readable in the browser, which is the point of these views.
    return JsonResponse(payload, json_dumps_params={"indent": 2})


def q1(request):
    return _json(checks.check_q1_synchronous())


def q2(request):
    return _json(checks.check_q2_same_thread())


def q3(request):
    return _json(checks.check_q3_same_transaction())
