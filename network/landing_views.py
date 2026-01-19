from django.shortcuts import render


def landing(request):
    """
    Public marketing landing page for suqsphere.com.
    The full web app is intentionally disabled for now.
    """
    return render(request, "network/landing.html")

