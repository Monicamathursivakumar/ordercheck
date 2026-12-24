# Business rules

BR-01: Requests of ₹50,000 or less may be automatically approved when no escalation applies.

BR-02: Requests above ₹50,000 and up to ₹1,00,000 require manager approval.

BR-03: Requests above ₹1,00,000 require manager approval followed by senior approval.

BR-04: Requests exceeding available department budget are rejected.

BR-05: Quantities must be positive integers.

BR-06: Quantity cannot exceed available stock.

BR-07/08: Requesters cannot approve their own request.

BR-09: Only pending eligible requests can be reviewed.

BR-10: Rejected and cancelled requests cannot be approved later.

BR-11: The idempotency key prevents technical duplicate submission.

BR-12: Submission, approval, rejection, cancellation and policy activation create audit records.

BR-15: Every submitted order stores the active policy version.

BR-18: The same manager cannot complete both approval stages.

The rule engine evaluates mandatory restrictions and budget/stock checks before approval limits and risk escalation.
