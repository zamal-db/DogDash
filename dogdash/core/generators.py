import re
import random
from datetime import datetime, timedelta
from typing import Dict, Set

import dateparser
from faker import Faker

from dogdash.config import EntityType, MONTHS_EN, MONTHS_DE, ROLE_ACRONYMS

_fake_de = Faker("de_DE")
_fake_en = Faker("en_US")


class ReplacementGenerator:
    def __init__(self):
        self._used: Set[str] = set()
        self._cache: Dict[str, str] = {}

    def generate(self, entity_type: EntityType, original: str) -> str:
        cache_key = f"{entity_type.value}:{original.lower()}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        dispatch = {
            EntityType.PERSON: self._person,
            EntityType.ORGANIZATION: self._organization,
            EntityType.DATE: self._date,
            EntityType.IDENTIFIER: self._identifier,
            EntityType.EMAIL: self._email,
            EntityType.PHONE: self._phone,
            EntityType.FINANCIAL: self._financial,
            EntityType.LOCATION: self._location,
            EntityType.URL: self._url,
            EntityType.ACRONYM: self._acronym,
        }

        gen = dispatch.get(entity_type, lambda o: f"[{entity_type.value}]")
        result = gen(original)
        self._cache[cache_key] = result
        self._used.add(result.lower())
        return result

    def _unique(self, gen_fn, max_tries=500):
        for _ in range(max_tries):
            v = gen_fn()
            if v.lower() not in self._used:
                self._used.add(v.lower())
                return v
        v = f"{gen_fn()} {random.randint(10, 99)}"
        self._used.add(v.lower())
        return v

    def _person(self, original):
        return self._unique(_fake_de.name)

    def _organization(self, original):
        return self._unique(_fake_de.company)

    def _date(self, original):
        try:
            parsed = dateparser.parse(original, languages=["de", "en"])
            if not parsed:
                return "[DATE]"
            year = max(2000, min(2025, parsed.year))
            parsed = parsed.replace(year=year)
            fake_dt = None
            for _ in range(100):
                delta = timedelta(days=random.randint(-1825, 1825))
                cand = parsed + delta
                if 2000 <= cand.year <= 2025:
                    fake_dt = cand
                    break
            if fake_dt is None:
                fake_dt = datetime(
                    2000 + random.randint(0, 25),
                    random.randint(1, 12),
                    random.randint(1, 28),
                )
            low = original.lower().strip()
            if any(low.startswith(m) for m in MONTHS_EN):
                return fake_dt.strftime("%b %d, %Y").replace(" 0", " ")
            if any(low.startswith(m) for m in MONTHS_DE):
                return fake_dt.strftime("%d. %B %Y")
            if re.match(r"\d{1,2}\s+[A-Za-z\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df]+\s+\d{4}", original.strip()):
                return fake_dt.strftime("%d %B %Y")
            if re.match(r"\d{1,2}[./-]\d{1,2}[./-]\d{2,4}", original.strip()):
                return fake_dt.strftime("%d.%m.%Y")
            if re.match(r"[A-Za-z\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df]+\s+\d{4}", original.strip()):
                return fake_dt.strftime("%B %Y")
            if re.match(r"\d{4}", original.strip()):
                return fake_dt.strftime("%Y")
            return fake_dt.strftime("%B %Y")
        except Exception:
            return "[DATE]"

    def _identifier(self, original):
        chars = []
        for c in original:
            if c.isalpha():
                chars.append(random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
            elif c.isdigit():
                chars.append(random.choice("0123456789"))
            else:
                chars.append(c)
        return "".join(chars)

    def _email(self, original):
        return self._unique(_fake_en.email)

    def _phone(self, original):
        return self._unique(_fake_de.phone_number)

    def _financial(self, original):
        if len(original) >= 15:
            return self._unique(_fake_de.iban)
        return self._identifier(original)

    def _location(self, original):
        return self._unique(_fake_de.city)

    def _url(self, original):
        return self._unique(_fake_en.url)

    def _acronym(self, original):
        if original in ROLE_ACRONYMS:
            return original
        n = len(original)
        return self._unique(
            lambda: "".join(random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(n))
        )
