"""Helpers shared by the ICD-10 suggester notebooks: cleaning, ranking and evaluation."""

import re

import numpy as np

# A prediction is "right" at a level if the first n characters of the code match.
LEVELS = {"category (3 characters)": 3,
          "subcategory (4 characters)": 4,
          "full code (up to 7)": 7}


def clean_description(text):
    """Remove administrative wording that clinical free text never uses."""
    text = re.sub(r",?\s*(subsequent|initial) encounter", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(unspecified|not specified as traumatic)\b", "", text, flags=re.IGNORECASE)
    return " ".join(text.split())


def top_k_codes(similarity, candidate_codes, k=3):
    """For every query, return the k most similar candidate codes (best first)."""
    ranked = np.argsort(-similarity, axis=1)[:, :k]
    return candidate_codes[ranked]


def evaluate(method_name, top_codes, true_codes):
    """Top-1 and top-3 accuracy (in %) at each level, returned as a list of result rows."""
    rows = []
    for level_name, n_characters in LEVELS.items():
        true_prefix = np.array([code[:n_characters] for code in true_codes])
        top1_prefix = np.array([code[:n_characters] for code in top_codes[:, 0]])
        top1_pct = 100 * np.mean(top1_prefix == true_prefix)
        top3_pct = 100 * np.mean([truth_code in {code[:n_characters] for code in row}
                                  for truth_code, row in zip(true_prefix, top_codes)])
        rows.append({"method": method_name, "level": level_name,
                     "top1_pct": round(float(top1_pct), 1),
                     "top3_pct": round(float(top3_pct), 1),
                     "n_test": len(true_codes)})
    return rows