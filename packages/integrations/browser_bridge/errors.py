class BrowserBridgeError(RuntimeError):
    """Base error for browser-bridge integration."""


class BrowserBridgeUnavailable(BrowserBridgeError):
    """browser-bridge is not reachable."""


class BrowserBridgeTimeout(BrowserBridgeError):
    """browser-bridge request timed out."""


class BrowserBridgeWorkflowError(BrowserBridgeError):
    """browser-bridge workflow returned an error."""


class BrowserBridgeCapabilityMissing(BrowserBridgeError):
    """Requested browser-bridge capability is missing."""
