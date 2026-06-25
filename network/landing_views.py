from django.shortcuts import render


def landing(request):
    """Public marketing homepage for suqsphere.com."""
    return render(request, "network/landing.html")


def landing_about(request):
    return render(request, "network/landing_about.html")


def landing_vendors(request):
    return render(request, "network/landing_vendors.html")


def landing_contact(request):
    return render(request, "network/landing_contact.html")
