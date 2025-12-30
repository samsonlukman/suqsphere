"""
View for serving Android App Links assetlinks.json file
"""
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import cache_control


@require_GET
@cache_control(max_age=3600)  # Cache for 1 hour
def assetlinks_json(request):
    """
    Serve Android App Links assetlinks.json file
    This file is used by Android to verify app links
    """
    assetlinks_data = [
        {
            "relation": [
                "delegate_permission/common.handle_all_urls",
                "delegate_permission/common.get_login_creds"
            ],
            "target": {
                "namespace": "android_app",
                "package_name": "com.app.suqsphere",
                "sha256_cert_fingerprints": [
                    "50:54:CA:7F:0E:D5:26:27:83:D9:70:7B:BA:AC:69:2F:3D:26:D5:8C:FA:1D:5C:83:14:39:B3:B4:F2:84:43:F2",
                    "FB:4A:AE:B3:6C:F6:7B:12:95:ED:7C:49:B2:0D:66:E0:75:5A:80:AB:68:5B:18:0F:D0:25:33:E6:70:84:53:74"
                ]
            }
        }
    ]
    
    return JsonResponse(assetlinks_data, safe=False, json_dumps_params={'indent': 2})

