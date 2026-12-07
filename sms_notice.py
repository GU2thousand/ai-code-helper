from policy import notice_label


def assemble_sms(settings):
    return f"SMS policy: {notice_label(settings)}"
