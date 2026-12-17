from dataclasses import dataclass


@dataclass
class ProviderResult:
    sent: bool
    provider_message_id: str = ''
    error: str = ''
