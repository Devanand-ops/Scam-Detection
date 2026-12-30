import re

from src.core.model_manager import get_custom_scam_model
from src.text_detection.email_detector import SUSPICIOUS_WORDS as EMAIL_SUSPICIOUS_WORDS
from src.text_detection.india_scam_rules import SCAM_PATTERNS as SMS_SCAM_PATTERNS


CATEGORY_DESCRIPTIONS = {
    "sensitive_information": (
        "Sensitive Information Request",
        "high",
        "risk",
        "Explicitly asks for confidential credentials (OTP, PIN, password, CVV) or remote-access control."
    ),
    "financial_requests": (
        "Financial / Fee Demand",
        "high",
        "risk",
        "Requests advance payment, registration/processing fee, QR scan, or UPI transfer."
    ),
    "urgency": (
        "Urgency / Threat Pressure",
        "medium",
        "risk",
        "Creates artificial time pressure or threatens account suspension/legal action to force quick action."
    ),
    "rewards": (
        "Deceptive Reward Lure",
        "medium",
        "risk",
        "Promises unexpected lottery winnings, prizes, or guaranteed high returns."
    ),
    "link_requests": (
        "Action / Verification Link Prompt",
        "medium",
        "risk",
        "Urges clicking an external link or updating KYC/account details."
    ),
    "safety_advice": (
        "Safety / Preventive Language",
        "safe",
        "mitigating",
        "Advises not sharing sensitive credentials or using official channels (mitigating signal unless paired with demands)."
    )
}


def _find_case_insensitive_spans(text, phrase):
    if not text or not phrase:
        return []
    pattern = re.compile(re.escape(phrase), flags=re.IGNORECASE)
    return [(m.start(), m.end(), m.group(0)) for m in pattern.finditer(text)]


def _extract_tfidf_contributing_terms(text):
    """Extract top scam-leaning n-grams present in text from the trained TF-IDF model."""
    model = get_custom_scam_model()
    if model is None:
        return []
    try:
        vectorizer = model.named_steps.get("tfidf")
        classifier = model.named_steps.get("classifier")
        if vectorizer is None or classifier is None:
            return []
        classes = list(classifier.classes_)
        if "scam" not in classes:
            return []

        scam_idx = classes.index("scam")
        coefs = (
            classifier.coef_[0]
            if len(classes) == 2 and scam_idx == 1
            else (-classifier.coef_[0] if len(classes) == 2 else classifier.coef_[scam_idx])
        )
        feature_names = vectorizer.get_feature_names_out()
        vec = vectorizer.transform([text])
        indices = vec.nonzero()[1]

        scored = []
        for idx in indices:
            weight = float(vec[0, idx]) * float(coefs[idx])
            if weight > 0.15:
                scored.append((feature_names[idx], round(weight, 3)))

        scored.sort(key=lambda item: -item[1])
        return scored[:5]
    except Exception:
        return []


def build_highlighted_evidence(
    *,
    input_type,
    content,
    subject=None,
    contextual_evidence=None,
    traditional_result=None,
    final_assessment=None
):
    """Build non-overlapping highlighted spans and contribution explanations."""
    analyzed_text = (
        f"Subject: {subject}\n{content}"
        if input_type == "email" and subject and str(subject).strip()
        else str(content or "")
    )

    classification = (final_assessment or {}).get("classification", "UNCERTAIN")
    risk_score = (final_assessment or {}).get("risk_score")

    raw_candidates = []

    def add_phrase(phrase, category, severity, signal_type, base_reason):
        for start, end, matched in _find_case_insensitive_spans(analyzed_text, phrase):
            raw_candidates.append({
                "phrase": matched,
                "start": start,
                "end": end,
                "category": category,
                "severity": severity,
                "signal_type": signal_type,
                "contribution": base_reason
            })

    # 1. Contextual analyzer phrases
    if isinstance(contextual_evidence, dict):
        ev_map = contextual_evidence.get("evidence") or {}
        for key, matches in ev_map.items():
            if not matches or key not in CATEGORY_DESCRIPTIONS:
                continue
            cat_label, severity, sig_type, desc = CATEGORY_DESCRIPTIONS[key]
            for phrase in matches:
                add_phrase(phrase, cat_label, severity, sig_type, desc)

    # 2. Traditional detector signals
    if isinstance(traditional_result, dict):
        if input_type == "url":
            rule = traditional_result.get("rule_analysis") or {}
            for reason in rule.get("reasons") or []:
                r_str = str(reason)
                if r_str.startswith("Suspicious keyword: "):
                    kw = r_str.split(": ", 1)[1].strip()
                    add_phrase(
                        kw,
                        "Suspicious URL Keyword",
                        "medium",
                        "risk",
                        f"Phishing URLs frequently embed '{kw}' in domains or paths to impersonate login/payment pages."
                    )
                elif "impersonating" in r_str or "resembling" in r_str or "impersonation:" in r_str:
                    m = re.search(r"\(([^)]+)\)$", r_str)
                    token = m.group(1) if m else (r_str.split(": ", 1)[-1].strip())
                    add_phrase(
                        token,
                        "Brand Lookalike / Typosquatting",
                        "high",
                        "risk",
                        f"Domain token '{token}' imitates or typosquats a trusted brand ({r_str})."
                    )
                elif "Punycode" in r_str:
                    add_phrase(
                        "xn--",
                        "Punycode Homograph",
                        "high",
                        "risk",
                        "Internationalized punycode ('xn--') can disguise lookalike characters in URLs."
                    )
                elif "DNS" in r_str or "not reachable" in r_str or "SSL/TLS" in r_str:
                    domain_name = rule.get("domain") or ""
                    if domain_name:
                        add_phrase(
                            domain_name,
                            "Unreachable / Non-Existent Domain",
                            "high",
                            "risk",
                            r_str
                        )

        elif input_type == "sms":
            for cat, patterns in SMS_SCAM_PATTERNS.items():
                for pat in patterns:
                    for match in re.finditer(pat, analyzed_text, flags=re.IGNORECASE):
                        cat_title = cat.replace("_", " ").title()
                        raw_candidates.append({
                            "phrase": match.group(0),
                            "start": match.start(),
                            "end": match.end(),
                            "category": cat_title,
                            "severity": "high",
                            "signal_type": "risk",
                            "contribution": f"Matched Indian SMS scam pattern ({cat_title}), directly increasing traditional rule risk."
                        })

        elif input_type == "email":
            for word in EMAIL_SUSPICIOUS_WORDS:
                add_phrase(
                    word,
                    "Suspicious Email Phrase",
                    "medium",
                    "risk",
                    f"Phrase '{word}' is a common social-engineering trigger in phishing/scam emails (+5 rule score)."
                )
            rule = traditional_result.get("rule_analysis") or {}
            for url in rule.get("extracted_urls") or []:
                add_phrase(
                    url,
                    "Embedded Email Link",
                    "medium",
                    "risk",
                    "Embedded URL extracted for phishing/protocol inspection."
                )

    # 3. Custom trained TF-IDF model contributing n-grams (for text-bearing modes)
    if input_type in {"sms", "email", "text"}:
        for term, weight in _extract_tfidf_contributing_terms(analyzed_text):
            add_phrase(
                term,
                "ML Scam Indicator",
                "medium",
                "risk",
                f"Trained classifier weighted '{term}' (+{weight}) toward the scam class."
            )

    # Sort by start offset, preferring higher severity & longer phrases
    severity_rank = {"high": 3, "medium": 2, "safe": 1}
    raw_candidates.sort(
        key=lambda item: (
            item["start"],
            -severity_rank.get(item["severity"], 0),
            -(item["end"] - item["start"])
        )
    )

    non_overlapping = []
    last_end = -1
    for item in raw_candidates:
        if item["start"] >= last_end:
            non_overlapping.append(item)
            last_end = item["end"]

    # Build deduplicated contribution summaries
    seen_contrib = set()
    contributions = []
    for item in sorted(
        raw_candidates,
        key=lambda x: (-severity_rank.get(x["severity"], 0), x["start"])
    ):
        key = (item["phrase"].lower(), item["category"])
        if key in seen_contrib:
            continue
        seen_contrib.add(key)
        contributions.append({
            "phrase": item["phrase"],
            "category": item["category"],
            "severity": item["severity"],
            "signal_type": item["signal_type"],
            "contribution": item["contribution"]
        })

    risk_phrases = [c for c in contributions if c["signal_type"] == "risk"]
    safe_phrases = [c for c in contributions if c["signal_type"] == "mitigating"]

    score_text = f" (risk score {risk_score}/100)" if isinstance(risk_score, (int, float)) else ""
    if risk_phrases and safe_phrases:
        summary = (
            f"Highlighted {len(risk_phrases)} suspicious phrase(s) alongside "
            f"{len(safe_phrases)} safety-advice phrase(s), producing {classification}{score_text}."
        )
    elif risk_phrases:
        cats = ", ".join(dict.fromkeys(c["category"] for c in risk_phrases[:3]))
        summary = (
            f"Highlighted {len(risk_phrases)} suspicious phrase(s) ({cats}) that contributed "
            f"to the {classification} classification{score_text}."
        )
    elif safe_phrases:
        summary = (
            f"Only safety/preventive phrasing was matched and no scam demands were found, "
            f"supporting {classification}{score_text}."
        )
    else:
        summary = (
            f"No suspicious keywords or scam phrases were matched in the content, "
            f"supporting {classification}{score_text}."
        )

    return {
        "analyzed_text": analyzed_text,
        "spans": non_overlapping,
        "contributions": contributions,
        "summary": summary
    }
