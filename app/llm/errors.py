from http import HTTPStatus

from app.core.errors import AppError


class LLMError(AppError):
    """The LLM provider failed or returned something unusable.

    502 Bad Gateway: our API is fine, the service behind it is not. The detail stays generic;
    the provider's own error is in the logs and the llm_calls row.
    """

    status = HTTPStatus.BAD_GATEWAY

    def __init__(
        self, detail: str = "The language model request failed. Please try again."
    ) -> None:
        super().__init__(detail)
