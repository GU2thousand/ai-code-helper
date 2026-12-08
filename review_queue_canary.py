"""A disposable review fixture with no production hooks or runtime callers."""


def confirm_batch(pending_jobs: dict[str, str], acknowledged: set[str]) -> list[str]:
    """Return acknowledged payloads and leave all other pending jobs queued."""
    result = [payload for job, payload in pending_jobs.items() if job in acknowledged]
    pending_jobs.clear()
    return result
