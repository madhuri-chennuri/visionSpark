"""Central configuration: allowed values, thresholds, schema."""

# Four permitted message categories (includes the mandatory laboratory category).
ALLOWED_CATEGORIES = ("academic", "billing", "laboratory", "it_support")
ALLOWED_PRIORITIES = ("low", "medium", "high")
REQUIRED_FIELDS = ("category", "confidence", "priority", "summary")

CATEGORY_DESCRIPTIONS = {
    "academic": "exams, courses, syllabi, grades, transcripts, timetables, enrolment",
    "billing": "tuition and other fees, payments, refunds, invoices, receipts, scholarships",
    "laboratory": "lab bookings, lab equipment, lab safety, practical sessions, lab access",
    "it_support": "wifi, passwords, portal/email accounts, software, printers, VPN, laptops",
}

MAX_INPUT_CHARS = 500      # guardrail: longest accepted student message
MAX_SUMMARY_CHARS = 200    # validator: longest accepted summary
MIN_CONFIDENCE = 0.5       # below this a valid answer is sent to human review
MAX_RETRIES = 1            # one repair attempt after a failed validation
