import re
from typing import Dict, List, Set, Tuple, Optional, Callable

from dogdash.config import EntityType, DetectedEntity, CUSTOM_REPLACEMENTS
from dogdash.core.detectors import (
    SpacyDetector, PresidioDetector, RegexDetector,
    ExcelDetector, AcronymDetector, merge_entities,
)
from dogdash.core.generators import ReplacementGenerator
from dogdash.core.document import load_text, save_anonymized
from dogdash.core.excel_loader import load_excel_terms


ProgressFn = Callable[[int, str], None]


class DogDashAnonymizer:
    def __init__(
        self,
        enabled_types: Set[EntityType],
        excel_path: Optional[str] = None,
        prefer_de: bool = True,
    ):
        self.enabled = enabled_types
        self.excel_path = excel_path
        self.spacy = SpacyDetector(prefer_de=prefer_de)
        self.presidio = PresidioDetector()
        self.regex = RegexDetector()
        self.excel_det = ExcelDetector()
        self.acronym_det = AcronymDetector()
        self.generator = ReplacementGenerator()

    def process(
        self, filepath: str, progress_fn: Optional[ProgressFn] = None
    ) -> Tuple[str, List[Tuple[str, str, str, int]]]:
        def p(pct, msg):
            if progress_fn:
                progress_fn(pct, msg)

        p(5, "Extracting text\u2026")
        text = load_text(filepath)

        p(15, "Running spaCy NER\u2026")
        all_entities: List[DetectedEntity] = []
        all_entities.extend(self.spacy.detect(text))

        p(30, "Running Presidio analysis\u2026")
        all_entities.extend(self.presidio.detect(text))

        p(45, "Detecting patterns (dates, IDs, emails\u2026)")
        all_entities.extend(self.regex.detect(text))

        p(55, "Matching Excel lookup terms\u2026")
        if self.excel_path:
            terms_by_type, term_to_type = load_excel_terms(self.excel_path)
            all_entities.extend(self.excel_det.detect(text, terms_by_type, term_to_type))

        p(65, "Scanning acronyms\u2026")
        known = {e.text for e in all_entities}
        all_entities.extend(self.acronym_det.detect(text, known))

        p(75, "Merging & filtering entities\u2026")
        merged = merge_entities(all_entities)
        filtered = [e for e in merged if e.entity_type in self.enabled]

        p(85, "Generating replacements\u2026")
        replacement_map: Dict[str, str] = {}
        rows: List[Tuple[str, str, str, int]] = []

        for ent in filtered:
            if ent.text in replacement_map:
                continue
            fake = self.generator.generate(ent.entity_type, ent.text)
            if fake == ent.text:
                continue
            replacement_map[ent.text] = fake
            count = len(re.findall(rf"(?iu)\b{re.escape(ent.text)}\b", text))
            rows.append((ent.entity_type.value, ent.text, fake, count))

        for orig, repl in CUSTOM_REPLACEMENTS.items():
            if orig not in replacement_map:
                replacement_map[orig] = repl
                count = text.count(orig)
                if count > 0:
                    rows.append(("CUSTOM", orig, repl, count))

        rows.sort(key=lambda r: (r[0], -r[3], -len(r[1])))

        p(92, "Saving anonymized document\u2026")
        out_path = save_anonymized(filepath, replacement_map)

        p(100, "Done!")
        return out_path, rows
