"""Security middleware every site installs."""


class PermissionsPolicyMiddleware:
    """Switch off browser features the sites have no use for.

    The header is set only when a view has not set one, so a page that needs a feature can
    send its own policy.
    """

    POLICY = (
        "accelerometer=(), camera=(), geolocation=(), gyroscope=(), microphone=(), "
        "payment=(), usb=(), interest-cohort=()"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Permissions-Policy", self.POLICY)
        return response
