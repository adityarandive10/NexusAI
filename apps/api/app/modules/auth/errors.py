class AuthenticationConfigurationError(RuntimeError):
    pass


class IdentityProviderUnavailableError(RuntimeError):
    pass


class InvalidAccessTokenError(RuntimeError):
    pass
