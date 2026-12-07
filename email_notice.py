from policy import notice_label


def assemble_email(settings):
    return f"Email policy: {notice_label(settings)}"
