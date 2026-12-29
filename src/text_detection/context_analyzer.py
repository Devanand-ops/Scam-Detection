
import re
import unicodedata


SAFETY_PATTERNS = [
    r"\bnever\s+(share|disclose|reveal|provide|enter)\b",
    r"\b(do not|don't)\s+(share|pay|click|disclose|provide|enter|scan)\b",
    r"\bbeware of\b",
    r"\bprotect yourself\b",
    r"\breport suspicious\b",
    r"\bavoid sharing\b",
    r"\bwill never ask\b",
    r"\bno payment is required\b",
    r"\bofficial (app|website|channel|channels)\b"
]


SENSITIVE_PATTERNS = [
    r"\b(share|send|provide|enter|submit|reveal|reply with)\b"
    r".{0,50}\b(otp|password|upi pin|atm pin|pin|cvv|verification code|bank details)\b",

    r"\b(otp|password|upi pin|atm pin|cvv|verification code)\b"
    r".{0,30}\b(required|needed)\b",

    r"\b(install|download)\b.{0,30}\b(anydesk|teamviewer|remote access)\b"
]


PAYMENT_PATTERNS = [
    r"\bpay\b.{0,60}\b(fee|deposit|charge|amount|tax)\b",

    r"\b(registration|processing|verification|customs|release|delivery|joining|training)\s+(fee|charge)\b",

    r"\b(refundable|security|advance)\s+(deposit|payment|fee)\b",

    r"\bpay\s*(?:rs\.?|inr|₹)\s*\d+",

    r"\btransfer\b.{0,30}\b(money|funds|rs\.?|inr|₹)\b",

    r"\bscan\b.{0,25}\bqr(?:\s*code)?\b.{0,30}\b(receive|get|refund|money)\b",

    r"\bapprove\b.{0,25}\b(upi|payment|collect)\s+request\b"
]


URGENCY_PATTERNS = [
    r"\bimmediately\b",
    r"\bact now\b",
    r"\burgent\b",
    r"\blast chance\b",
    r"\bwithin\s+\d+\s*(minutes?|hours?)\b",
    r"\baccount\b.{0,40}\b(blocked|suspended|closed)\b",
    r"\blegal action\b",
    r"\barrest warrant\b"
]


REWARD_PATTERNS = [
    r"\bclaim\b.{0,40}\b(prize|reward|cashback)\b",
    r"\bwon\b.{0,30}\b(lottery|prize)\b",
    r"\bguaranteed returns\b",
    r"\bfree money\b",
    r"\bdouble your money\b"
]


LINK_PATTERNS = [
    r"\bclick\b.{0,30}\b(link|here)\b",
    r"\bverify\b.{0,30}\b(account|identity)\b",
    r"\bupdate\b.{0,30}\bkyc\b"
]


def normalize_text(text):

    if not isinstance(text, str):

        raise ValueError("Input must be a string.")

    text = unicodedata.normalize("NFKC", text)

    text = text.lower()

    text = text.replace("’", "'")

    return re.sub(r"\s+", " ", text).strip()


NEGATION_PREFIX_PATTERN = re.compile(
    r"\b(?:never|do not|don't|dont|avoid|not to|should not|shouldn't|must not|mustn't|will never)\s+$"
)


def find_matches(text, patterns, ignore_negated=False):

    matches = []

    for pattern in patterns:

        for match in re.finditer(pattern, text):

            if ignore_negated:
                prefix = text[max(0, match.start() - 30):match.start()]
                if NEGATION_PREFIX_PATTERN.search(prefix):
                    continue

            matches.append(match.group())

    return list(dict.fromkeys(matches))


def analyze_context(content):

    text = normalize_text(content)

    evidence = {
        "safety_advice": find_matches(
            text, SAFETY_PATTERNS
        ),

        "sensitive_information": find_matches(
            text, SENSITIVE_PATTERNS, ignore_negated=True
        ),

        "financial_requests": find_matches(
            text, PAYMENT_PATTERNS, ignore_negated=True
        ),

        "urgency": find_matches(
            text, URGENCY_PATTERNS
        ),

        "rewards": find_matches(
            text, REWARD_PATTERNS
        ),

        "link_requests": find_matches(
            text, LINK_PATTERNS, ignore_negated=True
        )
    }

    warning_categories = [
        category
        for category, matches in evidence.items()
        if category != "safety_advice" and matches
    ]

    has_safety_advice = bool(
        evidence["safety_advice"]
    )

    has_warning_signs = bool(
        warning_categories
    )

    if has_safety_advice and has_warning_signs:

        context_type = "MIXED_CONTEXT"

        explanation = (
            "Safety-related language and suspicious "
            "phrases coexist. Contextual review is required."
        )

    elif has_safety_advice:

        context_type = "SAFETY_ADVICE"

        explanation = (
            "The message contains preventive "
            "or safety-related language."
        )

    elif has_warning_signs:

        context_type = "WARNING_SIGNALS_PRESENT"

        explanation = (
            "The message contains phrases associated "
            "with potential scam activity."
        )

    else:

        context_type = "NO_CONTEXTUAL_SIGNALS"

        explanation = (
            "No supported contextual patterns were found."
        )

    return {
        "context_type": context_type,
        "has_safety_advice": has_safety_advice,
        "has_warning_signs": has_warning_signs,
        "warning_categories": warning_categories,
        "evidence": evidence,
        "explanation": explanation
    }
