"""
View for serving app-ads.txt (IAB Tech Lab spec).
Publish at the root of your developer website, e.g. https://suqsphere.com/app-ads.txt
"""
from django.http import HttpResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import cache_control


# IAB app-ads.txt: one line per ad system (google.com = Google AdMob/AdSense)
APP_ADS_TXT_CONTENT = """google.com, pub-2601694027807841, DIRECT, f08c47fec0942fa0
"""


@require_GET
@cache_control(max_age=86400)  # Cache 24 hours
def app_ads_txt(request):
    """Serve app-ads.txt with Content-Type text/plain; charset=utf-8."""
    return HttpResponse(
        APP_ADS_TXT_CONTENT.strip() + "\n",
        content_type="text/plain; charset=utf-8",
    )
