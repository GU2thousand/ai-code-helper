# Internal ownership

`email_notice.assemble_email` and `sms_notice.assemble_sms` call `policy.policy_label`.
The dispatch label lives in the policy module. Availability does not consult that module.
