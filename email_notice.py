from policy import policy_label


def assemble_email(settings):
    return f"Email policy: {policy_label(settings)}"
