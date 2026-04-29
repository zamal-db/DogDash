from enum import Enum
from dataclasses import dataclass


class EntityType(str, Enum):
    PERSON = "PERSON"
    ORGANIZATION = "ORGANIZATION"
    DATE = "DATE"
    IDENTIFIER = "IDENTIFIER"
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    FINANCIAL = "FINANCIAL"
    LOCATION = "LOCATION"
    URL = "URL"
    ACRONYM = "ACRONYM"


ENTITY_DISPLAY = {
    EntityType.PERSON: ("\U0001F464", "Persons", "#f472b6"),
    EntityType.ORGANIZATION: ("\U0001F3E2", "Organizations", "#60a5fa"),
    EntityType.DATE: ("\U0001F4C5", "Dates", "#fbbf24"),
    EntityType.IDENTIFIER: ("\U0001F522", "IDs & Codes", "#a78bfa"),
    EntityType.EMAIL: ("\U0001F4E7", "Emails", "#34d399"),
    EntityType.PHONE: ("\U0001F4DE", "Phone Numbers", "#fb923c"),
    EntityType.FINANCIAL: ("\U0001F4B3", "Financial", "#f87171"),
    EntityType.LOCATION: ("\U0001F4CD", "Locations", "#38bdf8"),
    EntityType.URL: ("\U0001F310", "URLs", "#818cf8"),
    EntityType.ACRONYM: ("\U0001F524", "Acronyms", "#c084fc"),
}

DEFAULT_ENABLED = {
    EntityType.PERSON, EntityType.ORGANIZATION, EntityType.DATE,
    EntityType.IDENTIFIER, EntityType.EMAIL, EntityType.PHONE,
    EntityType.FINANCIAL, EntityType.ACRONYM,
}


@dataclass
class DetectedEntity:
    text: str
    entity_type: EntityType
    start: int
    end: int
    score: float = 1.0
    source: str = "unknown"


SPACY_LABEL_MAP = {
    "PER": EntityType.PERSON,
    "PERSON": EntityType.PERSON,
    "ORG": EntityType.ORGANIZATION,
    "LOC": EntityType.LOCATION,
    "GPE": EntityType.LOCATION,
    "DATE": EntityType.DATE,
    "MONEY": EntityType.FINANCIAL,
}

PRESIDIO_LABEL_MAP = {
    "PERSON": EntityType.PERSON,
    "ORGANIZATION": EntityType.ORGANIZATION,
    "LOCATION": EntityType.LOCATION,
    "DATE_TIME": EntityType.DATE,
    "EMAIL_ADDRESS": EntityType.EMAIL,
    "PHONE_NUMBER": EntityType.PHONE,
    "IBAN_CODE": EntityType.FINANCIAL,
    "CREDIT_CARD": EntityType.FINANCIAL,
    "IP_ADDRESS": EntityType.URL,
    "URL": EntityType.URL,
}

EXCEL_SHEET_MAP = {
    "Org Einheit": EntityType.ORGANIZATION,
    "LEs": EntityType.ORGANIZATION,
    "Audit Names": EntityType.PERSON,
    "IT Apps": EntityType.ACRONYM,
    "L2 Processes": EntityType.ORGANIZATION,
}

ROLE_ACRONYMS = {
    "CEO", "CFO", "COO", "CRO", "CCO", "CIO", "CTO", "CISO",
    "CHRO", "CMO", "CPO", "CDAO",
}

BLACKLIST_LOWER = {
    "findings", "recommendations", "title", "severity", "page", "date",
    "section", "executive summary", "appendices", "overview", "description",
    "executive management", "change management", "internal audit",
    "communication stream", "target date", "weaknesses", "compliance",
    "process map", "subpart a", "regulation", "credit", "group",
    "recommendation", "audit", "control", "legal", "unit",
}

GENERIC_STOP = {
    "audit", "legal", "management", "development", "testing", "execution",
    "compliance", "clearing", "distribution", "regulation", "risk", "quality",
}

PERSON_TITLES = {"mr", "mrs", "ms", "dr", "prof", "sir", "madam", "herr", "frau"}

SURNAME_PARTICLES = {
    "van", "von", "de", "del", "der", "da", "di", "la", "le",
    "bin", "al", "du", "dos", "das", "mc", "mac", "st", "st.",
}

ORG_SUFFIXES = {
    "gmbh", "ag", "se", "kg", "mbh", "llc", "ltd", "plc", "inc",
    "corp", "co.", "company", "holding", "stiftung", "kgaa", "ohg", "gbr",
}

ORG_KEYWORDS = {
    "group", "bank", "clearing", "operations", "compliance", "audit",
    "management", "services", "systems", "technology", "department",
    "committee", "board", "unit", "division", "office", "institute",
    "university", "gesellschaft", "verein", "bereich", "abteilung",
}

DOC_NOUNS = {
    "policy", "guideline", "guidelines", "report", "reports", "description",
    "recommendation", "recommendations", "finding", "findings", "regulation",
    "act", "conditions", "provisions", "matrix", "matrices", "process", "processes",
}

ROLE_WORDS = {
    "administrator", "officer", "chair", "chairman", "member", "responsible",
    "applicant", "auditor", "reviewer", "controller", "manager", "director",
    "executive", "board",
}

GENERIC_NON_NAME = {
    "business", "line", "criteria", "relevant", "legal", "entity", "area",
    "collateral", "transaction", "risk", "control", "matrices", "target",
    "date", "weakness", "weaknesses", "severity", "page", "communication",
    "stream", "review", "ropa", "data", "protection", "general", "federal",
    "the", "a", "an", "of", "and", "for", "to",
    "der", "die", "das", "ein", "eine", "und", "f\u00fcr", "zu",
}

MONTHS_EN = (
    "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep",
    "sept", "oct", "nov", "dec",
)

MONTHS_DE = (
    "januar", "februar", "m\u00e4rz", "maerz", "april", "mai", "juni",
    "juli", "august", "september", "oktober", "november", "dezember",
)

CUSTOM_REPLACEMENTS = {
    "Deutsche B\u00f6rse Group": "Allen Group",
    "IT Operation Management": "Technology Management",
}
