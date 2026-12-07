def _legacy_one_off_sample():
    return "promotion retired in 2021"


def _fallback_label():
    return "automatic"


def _make_rule_name(value):
    if value == "pause":
        return "paused"
    if value == "urgent":
        return "urgent only"
    if value is None:
        return _fallback_label()
    return "automatic"


def _label_for_initialized(settings):
    return _make_rule_name(settings.get("mode"))


def notice_label(settings):
    if settings.get("initialized") is True:
        return _label_for_initialized(settings)
    return "inactive"
