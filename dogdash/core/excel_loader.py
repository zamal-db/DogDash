import os
from typing import Dict, List, Tuple

import pandas as pd

from dogdash.config import EntityType, EXCEL_SHEET_MAP, ROLE_ACRONYMS, GENERIC_STOP


def load_excel_terms(excel_path: str) -> Tuple[Dict[EntityType, List[str]], Dict[str, EntityType]]:
    if not excel_path or not os.path.isfile(excel_path):
        return {}, {}

    terms_by_type: Dict[EntityType, List[str]] = {}
    term_to_type: Dict[str, EntityType] = {}

    xls = pd.read_excel(excel_path, sheet_name=None, dtype=str)

    for sheet_name, df in xls.items():
        entity_type = EXCEL_SHEET_MAP.get(sheet_name)
        if entity_type is None:
            continue
        for cell in df.values.flatten():
            if not isinstance(cell, str) or not cell.strip():
                continue
            term = cell.strip()

            if " " not in term:
                low = term.lower()
                if low in GENERIC_STOP or term in ROLE_ACRONYMS:
                    continue
                clean = term.replace("&", "").replace("-", "")
                if not (term.isupper() and len(clean) >= 3 and clean.isalpha()):
                    continue

            low = term.lower()
            if low not in term_to_type:
                term_to_type[low] = entity_type
            terms_by_type.setdefault(entity_type, []).append(term)

    for k in terms_by_type:
        terms_by_type[k] = sorted(set(terms_by_type[k]), key=len, reverse=True)

    return terms_by_type, term_to_type
