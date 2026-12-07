_MODE_LABELS = {
    "pause": "paused",
    "urgent": "urgent only",
}


def policy_label(settings):
    if settings.get("initialized") is not True:
        return "inactive"

    mode = settings.get("mode")
    if isinstance(mode, str):
        return _MODE_LABELS.get(mode, "automatic")
    return "automatic"
