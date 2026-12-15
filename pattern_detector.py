
import re


PATTERN_RULES = {

    "Nagging": [
        r"don't miss out",
        r"last chance",
        r"offer ends in",
        r"limited time offer",
        r"only \d+ left",
        r"selling fast",
        r"hurry up",
        r"act now",
        r"almost sold out",
        r"limited stock",
        r"selling out fast",
        r"offer expires",
        r"deal ends in",
        r"only \d+ remaining",
        r"\d+ people are viewing",
        r"\d+ people bought",
        r"grab it before",
        r"ending soon",
        r"limited time only",
        r"while stocks last",
        r"only \d+ items left"
    ],

    "Obstruction": [
        r"contact support to cancel",
        r"call us to cancel",
        r"call us to unsubscribe",
        r"cancellation is unavailable",
        r"cannot cancel online",
        r"contact customer service to cancel",
        r"cancellation not permitted",
        r"unable to unsubscribe",
        r"cancellation fee",
        r"cannot be cancelled"
    ],

    "Sneaking": [
        r"additional charges apply",
        r"hidden fees",
        r"extra fees apply",
        r"automatically renews",
        r"automatically charged",
        r"additional processing fee",
        r"handling fee",
        r"platform fee",
        r"convenience fee",
        r"service charges apply",
        r"charged after.*trial",
        r"automatic renewal",
        r"charges will be added"
    ],

    "Interface Interference": [
        r"no thanks,? i don't",
        r"no thanks,? i prefer",
        r"no,? i don't want to save",
        r"selected by default",
        r"preselected",
        r"no thanks.*miss out",
        r"no thanks.*pay more",
        r"no thanks.*lose",
        r"i don't want.*discount",
        r"i prefer paying full price"
    ],

    "Forced Action": [
        r"sign up to continue",
        r"login required to continue",
        r"create an account to proceed",
        r"register to continue",
        r"subscribe to continue",
        r"sign in to continue",
        r"download the app to continue",
        r"install.*app to continue",
        r"registration is mandatory",
        r"must create an account",
        r"login to view prices",
        r"sign up to view",
        r"login to unlock"
    ]
}


EXPLANATIONS = {

    "Nagging":
        "Possible promotional pressure, urgency or scarcity. "
        "Repeated exposure or misleading claims require verification.",

    "Obstruction":
        "Possible restriction or difficulty in completing "
        "a user-requested action.",

    "Sneaking":
        "Possible additional charges or recurring payments. "
        "Whether these were adequately disclosed requires review.",

    "Interface Interference":
        "Possible manipulation of user choices through "
        "interface wording or default selections.",

    "Forced Action":
        "Possible requirement to perform an additional "
        "action before accessing a service."
}


def detect_patterns(text, elements=None):

    results = []
    seen = set()

    elements = elements or []

    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace("\u2019", "'")

    def add_result(pattern, evidence, source, explanation):

        evidence = evidence.strip()

        key = (
            pattern,
            evidence.lower()
        )

        if key not in seen:

            seen.add(key)

            results.append({
                "pattern": pattern,
                "evidence": evidence,
                "source": source,
                "explanation": explanation
            })

    # TEXT ANALYSIS

    for category, rules in PATTERN_RULES.items():

        for rule in rules:

            for match in re.finditer(
                rule,
                text,
                re.IGNORECASE
            ):

                start = max(0, match.start() - 40)
                end = min(len(text), match.end() + 40)

                evidence = text[start:end]

                add_result(
                    category,
                    evidence,
                    "Website Text",
                    EXPLANATIONS[category]
                )

    # INTERFACE ANALYSIS

    for element in elements:

        label = str(
            element.get("text") or ""
        ).strip()

        label = label.replace("\u2019", "'")

        tag = str(
            element.get("tag") or ""
        ).lower()

        element_type = str(
            element.get("type") or ""
        ).lower()

        checked = element.get("checked", False)
        disabled = element.get("disabled", False)

        # PRESELECTED CONSENT OPTIONS

        if element_type == "checkbox" and checked:

            if re.search(
                r"newsletter|marketing|subscribe|"
                r"insurance|promotional|offers|"
                r"consent|personalized",
                label,
                re.IGNORECASE
            ):

                add_result(
                    "Interface Interference",
                    label,
                    "Interface Element",
                    "A consent or optional service "
                    "checkbox was already selected."
                )

        # DISABLED CANCELLATION BUTTONS

        if disabled and re.search(
            r"\b(cancel|unsubscribe|reject|opt out)\b",
            label,
            re.IGNORECASE
        ):

            add_result(
                "Obstruction",
                label,
                "Interface Element",
                "A cancellation or rejection control "
                "was disabled during the scan."
            )

        # MANIPULATIVE REJECTION WORDING

        if tag in ["button", "a"]:

            if re.search(
                r"no thanks.*(don't|prefer|lose|miss|pay more)",
                label,
                re.IGNORECASE
            ):

                add_result(
                    "Interface Interference",
                    label,
                    "Interface Element",
                    "The rejection option may use "
                    "emotionally manipulative wording."
                )

    # COUNTDOWN TIMER INDICATORS

    countdown_rule = (
        r"(?:offer|sale|deal|discount)"
        r".{0,40}(?:ends|expires)"
        r".{0,20}\d{1,2}:\d{2}(?::\d{2})?"
    )

    for match in re.finditer(
        countdown_rule,
        text,
        re.IGNORECASE
    ):

        add_result(
            "Nagging",
            match.group(),
            "Website Text",
            "A promotional countdown was detected. "
            "Its authenticity requires verification."
        )

    return results
