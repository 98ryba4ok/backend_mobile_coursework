from rest_framework.views import exception_handler
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    """Custom exception handler to format errors consistently"""
    response = exception_handler(exc, context)

    if response is not None:
        # Format error response to match FastAPI style
        if isinstance(response.data, dict):
            if 'detail' not in response.data:
                # Convert DRF field errors to detail message
                errors = []
                for field, messages in response.data.items():
                    if isinstance(messages, list):
                        for msg in messages:
                            errors.append(f"{field}: {msg}")
                    else:
                        errors.append(f"{field}: {messages}")
                response.data = {'detail': '; '.join(errors) if errors else str(response.data)}
        elif isinstance(response.data, list):
            response.data = {'detail': '; '.join(str(e) for e in response.data)}

    return response
