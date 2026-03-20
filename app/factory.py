from .schemas import EchoIn, EchoOut


class EchoStrategy:
    def process(self, msg: str) -> str:
        return msg


class UpperEcho(EchoStrategy):
    def process(self, msg: str) -> str:
        return msg.upper()


class EchoService:
    def __init__(self, strategy: EchoStrategy | None = None):
        self.strategy = strategy or EchoStrategy()

    def echo(self, payload: EchoIn) -> EchoOut:
        text = self.strategy.process(payload.message)
        return EchoOut(message=text, length=len(text))


def get_echo_service(kind: str | None = None) -> EchoService:
    if kind == "upper":
        return EchoService(strategy=UpperEcho())
    return EchoService()
