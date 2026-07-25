"""
config.py - Central configuration for PII Redaction Tool.

All tunable parameters live here so no magic numbers are scattered
throughout the codebase.
"""

# ---------------------------------------------------------------------------
# spaCy model
# ---------------------------------------------------------------------------
SPACY_MODEL: str = "en_core_web_sm"

# ---------------------------------------------------------------------------
# Entity labels treated as PII by spaCy NER
# ---------------------------------------------------------------------------
SPACY_PII_LABELS: list[str] = [
    "PERSON",   # names
    "ORG",      # organisations
    "GPE",      # geopolitical entities (cities, countries)
    "LOC",      # non-GPE locations
    "FAC",      # facilities (buildings, airports …)
]

# ---------------------------------------------------------------------------
# False-positive suppression
# ---------------------------------------------------------------------------

# Tokens shorter than this (in characters) are skipped as likely noise.
# Applies ONLY to spaCy / Presidio named-entity spans, not to regex hits.
MIN_ENTITY_LENGTH: int = 4

# Common English words that should never be treated as PII regardless of
# what NER assigns them.  Lower-case comparison is used.
ENTITY_STOPWORDS: set[str] = {
    "email", "phone", "name", "date", "address", "company", "id",
    "pan", "ssn", "dob", "fax", "url", "web", "ref", "no", "ny",
    "ca", "tx", "fl", "wa", "il", "pa", "oh", "ga", "nc", "mi",
    "confidential", "internal", "private", "draft", "copy",
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "monday", "tuesday", "wednesday", "thursday", "friday",
    "saturday", "sunday", "inc", "ltd", "llc", "corp", "co",
}

# ---------------------------------------------------------------------------
# Presidio recogniser language
# ---------------------------------------------------------------------------
PRESIDIO_LANGUAGE: str = "en"

# Presidio entity types to keep (others are discarded)
PRESIDIO_ENTITIES: list[str] = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "ORGANIZATION",
    "LOCATION",
    "US_SSN",
    "CREDIT_CARD",
    "DATE_TIME",
    "IP_ADDRESS",
    "US_PASSPORT",
    "IN_PAN",
    "IN_AADHAAR",
    "URL",
]

# Minimum Presidio confidence score (0-1) to accept a detection
PRESIDIO_MIN_SCORE: float = 0.4

# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------
REGEX_PATTERNS: dict[str, str] = {
    # Standard email
    "EMAIL": r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",

    # International phone (loose) – keeps (800) 555-1234, +91-9876543210, etc.
    "PHONE": (
        r"(?<!\d)"
        r"(?:\+?1[\s\-.]?)?"
        r"(?:\(?\d{3}\)?[\s\-.]?)"
        r"\d{3}[\s\-.]?\d{4}"
        r"(?!\d)"
    ),

    # US SSN  123-45-6789
    "SSN": r"\b(?!000|666|9\d{2})\d{3}[- ](?!00)\d{2}[- ](?!0000)\d{4}\b",

    # Credit card  – Visa/MC/Amex/Discover (with optional dashes/spaces)
    "CREDIT_CARD": (
        r"\b(?:4[0-9]{12}(?:[0-9]{3})?"
        r"|5[1-5][0-9]{14}"
        r"|3[47][0-9]{13}"
        r"|6(?:011|5[0-9]{2})[0-9]{12})"
        r"(?:[\s\-]\d{4}){0,3}\b"
    ),

    # Date of birth  – various formats
    "DOB": (
        r"\b(?:0?[1-9]|1[0-2])[/\-.](?:0?[1-9]|[12]\d|3[01])[/\-.]\d{2,4}\b"
        r"|(?:0?[1-9]|[12]\d|3[01])[/\-.](?:0?[1-9]|1[0-2])[/\-.]\d{2,4}\b"
        r"|\b(?:January|February|March|April|May|June|July|August|September|"
        r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"\s+\d{1,2},?\s+\d{4}\b"
    ),

    # IPv4
    "IPv4": (
        r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}"
        r"(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
    ),

    # IPv6 (full or compressed)
    "IPv6": (
        r"(?:(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}"
        r"|(?:[0-9a-fA-F]{1,4}:){1,7}:"
        r"|(?:[0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}"
        r"|::(?:[fF]{4}(?::0{1,4})?:)?(?:25[0-5]|2[0-4]\d|[01]?\d\d?)"
        r"(?:\.(?:25[0-5]|2[0-4]\d|[01]?\d\d?)){3})"
    ),

    # Indian Aadhaar – 12-digit groups of 4
    "AADHAAR": r"\b\d{4}\s\d{4}\s\d{4}\b",

    # Indian PAN  – AAAAA9999A
    "PAN": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",

    # Passport (US / generic 6-9 alphanumeric)
    "PASSPORT": r"\b[A-Z]{1,2}[0-9]{6,8}\b",

    # US/UK/Indian postal / pin codes
    "POSTAL_CODE": (
        r"\b\d{6}\b"                        # Indian PIN
        r"|\b\d{5}(?:[-\s]\d{4})?\b"       # US ZIP
        r"|[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}"  # UK postcode
    ),
}

# ---------------------------------------------------------------------------
# Faker locale
# ---------------------------------------------------------------------------
FAKER_LOCALE: str = "en_US"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_LEVEL: str = "INFO"
LOG_FILE: str = "pii_redaction.log"
