from rest_framework.views import exception_handler as drf_exception_handler


def artisan_exception_handler(exc, context):
    """
    Normalize errors to {"detail": "...", "errors": {field: [...]}}.
    Falls back to DRF defaults when shape does not apply.
    """
    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(data, dict):
        if "detail" in data and len(data) == 1:
            response.data = {"detail": data["detail"], "errors": {}}
        elif "detail" not in data:
            detail = "Validation failed."
            if isinstance(data, dict) and "non_field_errors" in data:
                nfe = data.get("non_field_errors")
                if isinstance(nfe, list) and nfe:
                    detail = str(nfe[0])
            response.data = {"detail": detail, "errors": data}
    elif isinstance(data, list):
        response.data = {"detail": "Validation failed.", "errors": {"non_field_errors": data}}

    return response
