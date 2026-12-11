"""Register Clearcote as a Hermes browser provider."""


def register(ctx) -> None:
    from .provider import ClearcoteBrowserProvider

    ctx.register_browser_provider(ClearcoteBrowserProvider())
