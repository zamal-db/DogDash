import re
from typing import List, Set

import spacy
import dateparser.search
from flashtext import KeywordProcessor

from dogdash.config import (
    DetectedEntity, EntityType, SPACY_LABEL_MAP, PRESIDIO_LABEL_MAP,
    ROLE_ACRONYMS, BLACKLIST_LOWER, PERSON_TITLES, SURNAME_PARTICLES,
    ORG_SUFFIXES, ORG_KEYWORDS, DOC_NOUNS, ROLE_WORDS, GENERIC_NON_NAME,
    MONTHS_EN, MONTHS_DE, GENERIC_STOP,
)

try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    HAS_PRESIDIO = True
except ImportError:
    HAS_PRESIDIO = False

_LEGAL_RE = re.compile(
    r"(?i)\b(article|chapter|section|subpart|annex|appendix|appendices|no\.?|number|numbers|\u00a7)\b"
)


def _clean(text: str) -> str:
    return text.strip().replace("\n", " ").strip(",.:; ")


def _strip_titles(name: str) -> str:
    words = name.split()
    while words and words[0].rstrip(".").lower() in PERSON_TITLES:
        words = words[1:]
    return " ".join(words)


def _too_noisy(text: str) -> bool:
    if len(text) > 80:
        return True
    if text.count("/") >= 2 or text.count("(") > 1 or text.count(")") > 1:
        return True
    if re.search(r"\d\.\d\.\d", text):
        return True
    return bool(_LEGAL_RE.search(text))


class SpacyDetector:
    def __init__(self, prefer_de: bool = True):
        self.nlp = self._load(prefer_de)

    @staticmethod
    def _load(prefer_de: bool):
        order = ["de_core_news_sm", "en_core_web_sm"] if prefer_de else ["en_core_web_sm", "de_core_news_sm"]
        for model in order:
            try:
                return spacy.load(model)
            except OSError:
                continue
        return spacy.load("en_core_web_sm")

    def detect(self, text: str) -> List[DetectedEntity]:
        doc = self.nlp(text)
        results = []
        for ent in doc.ents:
            raw = _clean(ent.text)
            if not raw or _too_noisy(raw) or raw.lower() in BLACKLIST_LOWER:
                continue

            entity_type = SPACY_LABEL_MAP.get(ent.label_)
            if entity_type is None:
                continue

            if entity_type == EntityType.PERSON:
                raw = _strip_titles(raw)
                if not self._person_valid(raw):
                    continue
            elif entity_type == EntityType.ORGANIZATION:
                if raw.isupper() and 3 <= len(raw) <= 10:
                    continue
                if not self._org_valid(raw):
                    if self._person_valid(raw):
                        entity_type = EntityType.PERSON
                    else:
                        continue

            results.append(DetectedEntity(
                text=raw, entity_type=entity_type,
                start=ent.start_char, end=ent.end_char,
                score=0.85, source="spacy",
            ))
        return results

    def _person_valid(self, text: str) -> bool:
        if not text or _too_noisy(text):
            return False
        words = text.split()
        if any(w.lower() in GENERIC_NON_NAME for w in words):
            return False
        if any(w.lower() in DOC_NOUNS or w.lower() in ROLE_WORDS for w in words):
            return False
        if any(w.isupper() and len(w) >= 3 for w in words):
            return False
        if re.search(r"\d", text):
            return False
        doc = self.nlp(text)
        props = sum(1 for t in doc if t.pos_ == "PROPN")
        nouns = sum(1 for t in doc if t.pos_ == "NOUN")
        if props >= 2 and nouns < props:
            return True
        parts = text.split()
        if len(parts) == 2 and parts[0].rstrip(".").lower() in SURNAME_PARTICLES and parts[1][0:1].isupper():
            return True
        return False

    def _org_valid(self, text: str) -> bool:
        if not text or _too_noisy(text) or _LEGAL_RE.search(text):
            return False
        words = [w.strip(",.").lower() for w in text.split()]
        if any(w in DOC_NOUNS or w in ROLE_WORDS for w in words):
            return False
        if any(w in ORG_SUFFIXES for w in words):
            return True
        doc = self.nlp(text)
        props = sum(1 for t in doc if t.pos_ == "PROPN")
        if any(w in ORG_KEYWORDS for w in words) and props >= 1:
            return True
        if len(words) >= 2 and not re.search(r"\d", text):
            return True
        return False


class PresidioDetector:
    def __init__(self):
        self.engine = None
        if not HAS_PRESIDIO:
            return
        try:
            configuration = {
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": "de", "model_name": "de_core_news_sm"}],
            }
            provider = NlpEngineProvider(nlp_configuration=configuration)
            nlp_engine = provider.create_engine()
            self.engine = AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=["de"])
        except Exception:
            try:
                self.engine = AnalyzerEngine()
            except Exception:
                pass

    def detect(self, text: str) -> List[DetectedEntity]:
        if not self.engine:
            return []
        try:
            lang = "de" if self._supports_de() else "en"
            results = self.engine.analyze(
                text=text, language=lang,
                entities=list(PRESIDIO_LABEL_MAP.keys()),
                score_threshold=0.4,
            )
            entities = []
            for r in results:
                entity_type = PRESIDIO_LABEL_MAP.get(r.entity_type)
                if entity_type is None:
                    continue
                raw = text[r.start:r.end].strip()
                if not raw or raw.lower() in BLACKLIST_LOWER:
                    continue
                entities.append(DetectedEntity(
                    text=raw, entity_type=entity_type,
                    start=r.start, end=r.end,
                    score=r.score, source="presidio",
                ))
            return entities
        except Exception:
            return []

    def _supports_de(self) -> bool:
        try:
            return "de" in self.engine.supported_languages
        except Exception:
            return False


class RegexDetector:
    def detect(self, text: str) -> List[DetectedEntity]:
        entities = []
        entities.extend(self._dates(text))
        entities.extend(self._identifiers(text))
        entities.extend(self._emails(text))
        entities.extend(self._phones(text))
        entities.extend(self._urls(text))
        return entities

    @staticmethod
    def _dates(text: str) -> List[DetectedEntity]:
        results = []
        date_matches = dateparser.search.search_dates(text, languages=["de", "en"]) or []
        for span, _ in date_matches:
            if len(span) <= 5:
                continue
            has_month = any(m in span.lower() for m in MONTHS_EN + MONTHS_DE)
            has_numeric = bool(re.search(r"\d{1,2}[./-]\d{1,2}[./-]\d{2,4}", span))
            if not has_month and not has_numeric:
                continue
            idx = text.find(span)
            if idx >= 0:
                results.append(DetectedEntity(
                    text=span, entity_type=EntityType.DATE,
                    start=idx, end=idx + len(span),
                    score=0.95, source="regex",
                ))

        month_re = (
            r"(?:jan(?:uar|uary)?|feb(?:ruar|ruary)?|m\u00e4rz|maerz|mar(?:ch)?|"
            r"apr(?:il)?|mai|jun(?:i|e)?|jul(?:i|y)?|aug(?:ust)?|"
            r"sep(?:t|tember)?|okt(?:ober)?|oct(?:ober)?|nov(?:ember)?|"
            r"dez(?:ember)?|dec(?:ember)?)"
        )
        for m in re.finditer(rf"\b{month_re}\s+\d{{4}}", text, flags=re.IGNORECASE):
            results.append(DetectedEntity(
                text=m.group(0).strip(), entity_type=EntityType.DATE,
                start=m.start(), end=m.end(),
                score=0.95, source="regex",
            ))
        return results

    @staticmethod
    def _identifiers(text: str) -> List[DetectedEntity]:
        results = []
        for m in re.finditer(r"\b[\w-]*\d[\w-]*\b", text):
            tok = m.group(0)
            if re.fullmatch(r"\d{4}", tok) and 1900 <= int(tok) <= 2100:
                continue
            if tok in {"S1", "S2", "S3", "S4"}:
                continue
            if not all(c.isalnum() or c in "_-" for c in tok):
                continue
            has_letter = any(c.isalpha() for c in tok)
            has_long_num = any(len(s) >= 3 for s in re.findall(r"\d+", tok))
            if has_letter or has_long_num:
                results.append(DetectedEntity(
                    text=tok, entity_type=EntityType.IDENTIFIER,
                    start=m.start(), end=m.end(),
                    score=0.9, source="regex",
                ))
        return results

    @staticmethod
    def _emails(text: str) -> List[DetectedEntity]:
        results = []
        for m in re.finditer(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text):
            results.append(DetectedEntity(
                text=m.group(0), entity_type=EntityType.EMAIL,
                start=m.start(), end=m.end(),
                score=0.99, source="regex",
            ))
        return results

    @staticmethod
    def _phones(text: str) -> List[DetectedEntity]:
        results = []
        for m in re.finditer(r"(?:\+\d{1,3}[\s.-]?)?\(?\d{2,5}\)?[\s.-]?\d{3,}[\s.-]?\d{2,}", text):
            tok = m.group(0)
            if len(re.findall(r"\d", tok)) >= 7:
                results.append(DetectedEntity(
                    text=tok, entity_type=EntityType.PHONE,
                    start=m.start(), end=m.end(),
                    score=0.8, source="regex",
                ))
        return results

    @staticmethod
    def _urls(text: str) -> List[DetectedEntity]:
        results = []
        for m in re.finditer(r"https?://[^\s<>\"']+", text):
            results.append(DetectedEntity(
                text=m.group(0), entity_type=EntityType.URL,
                start=m.start(), end=m.end(),
                score=0.99, source="regex",
            ))
        return results


class ExcelDetector:
    @staticmethod
    def detect(text, terms_by_type, term_to_type) -> List[DetectedEntity]:
        all_terms = []
        for terms in terms_by_type.values():
            all_terms.extend(terms)
        if not all_terms:
            return []

        kp = KeywordProcessor(case_sensitive=False)
        for t in all_terms:
            kp.add_keyword(t)

        found = kp.extract_keywords(text, span_info=True)
        spans = [(s, e, text[s:e]) for (_, s, e) in found]
        spans.sort(key=lambda x: (-(x[1] - x[0]), x[0]))

        chosen = []
        for s, e, kw in spans:
            overlap = any(not (e <= cs or s >= ce) for cs, ce, _ in chosen)
            if not overlap:
                chosen.append((s, e, kw))

        results = []
        for s, e, surface in chosen:
            entity_type = term_to_type.get(surface.lower())
            if not entity_type:
                continue
            if " " not in surface and (surface in ROLE_ACRONYMS or surface.lower() in GENERIC_STOP):
                continue
            results.append(DetectedEntity(
                text=surface, entity_type=entity_type,
                start=s, end=e,
                score=1.0, source="excel",
            ))
        return results


class AcronymDetector:
    @staticmethod
    def detect(text: str, exclude: Set[str]) -> List[DetectedEntity]:
        results = []
        for m in re.finditer(r"\b[A-Z\u00c4\u00d6\u00dc]{3,10}\b", text):
            tok = m.group(0)
            if tok in {"DATE", "ID"} or tok in ROLE_ACRONYMS or tok in exclude:
                continue
            start, end = m.start(), m.end()
            if start > 0 and text[start - 1] == "[" and end < len(text) and text[end] == "]":
                continue
            results.append(DetectedEntity(
                text=tok, entity_type=EntityType.ACRONYM,
                start=start, end=end,
                score=0.7, source="regex",
            ))
        return results


def merge_entities(all_entities: List[DetectedEntity]) -> List[DetectedEntity]:
    all_entities.sort(key=lambda e: (-(e.end - e.start), -e.score, e.start))
    merged = []
    for ent in all_entities:
        overlap = any(not (ent.end <= m.start or ent.start >= m.end) for m in merged)
        if not overlap:
            merged.append(ent)
    merged.sort(key=lambda e: e.start)
    return merged
