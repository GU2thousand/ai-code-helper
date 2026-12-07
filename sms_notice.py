from policy import policy_label


def assemble_sms(settings):
    return f"SMS policy: {policy_label(settings)}"
