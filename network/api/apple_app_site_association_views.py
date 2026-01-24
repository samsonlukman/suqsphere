"""
Serve the iOS Universal Links association file.

iOS expects this at:
- /.well-known/apple-app-site-association
and/or
- /apple-app-site-association
"""

import os
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import cache_control


@require_GET
@cache_control(max_age=3600)
def apple_app_site_association(request):
    team_id = os.environ.get("IOS_TEAM_ID", "").strip() or "TEAM_ID"
    bundle_id = os.environ.get("IOS_BUNDLE_ID", "").strip() or "com.app.suqsphere"

    data = {
        "applinks": {
            "apps": [],
            "details": [
                {
                    "appID": f"{team_id}.{bundle_id}",
                    "paths": [
                        "/post_content/*",
                        "/post/*",
                        "/product/*",
                        "/reel/*",
                        "/api/post/*",
                        "/api/products/*",
                        "/api/reels/*",
                    ],
                }
            ],
        }
    }

    # Must be JSON with no extension; Content-Type "application/json" is OK.
    return JsonResponse(data)

