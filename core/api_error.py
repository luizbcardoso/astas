"""What an external API's refusal means, in words a person can act on. A job that gets one fails with this message;
the answers already received stay cached, so running the job again continues where it stopped."""
import httpx

MEANING = {
    401: "the key was refused; check {key}",
    402: "the balance is not enough; add credit and run the job again",
    403: "access was denied; check {key} and the account",
    429: "the rate limit did not clear after the retries; run the job again later",
}


class ApiError(RuntimeError):
    pass


def raise_for(service: str, key: str, response: httpx.Response) -> None:
    if response.is_success:
        return
    meaning = MEANING.get(response.status_code, "the API answered with an error").format(key=key)
    raise ApiError(f"{service}: {meaning} (HTTP {response.status_code})")


def network_failed(service: str, error: httpx.TransportError) -> ApiError:
    return ApiError(f"{service}: the network failed after the retries ({type(error).__name__}); run the job again")
