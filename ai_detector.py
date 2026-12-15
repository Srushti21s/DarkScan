
import re
import torch

from functools import lru_cache
from threading import Lock
from transformers import pipeline

# =====================================
# CONFIGURATION
# =====================================

classifier = None

model_lock = Lock()

MAX_SEGMENTS = 8

BATCH_SIZE = 4

MIN_SCORE = 0.85

DEVICE = 0 if torch.cuda.is_available() else -1

LABELS = {

    "Nagging":
        "language pressuring users into making a decision",

    "Obstruction":
        "making cancellation or rejection difficult",

    "Sneaking":
        "concealing charges or unwanted payments",

    "Interface Interference":
        "manipulative wording influencing user choices",

    "Forced Action":
        "requiring unwanted actions to access a service",

    "Normal":
        "ordinary informational or commercial content"

}

PRIORITY_WORDS = re.compile(

    r"\b(cancel|unsubscribe|subscribe|renew|"
    r"charge|fee|payment|trial|limited|"
    r"offer|hurry|accept|reject|consent|"
    r"required|mandatory|continue|register|"
    r"discount|permission|decline|"
    r"account|exclusive|expire|"
    r"automatically|remaining|"
    r"checkout|only|must)\b",

    re.IGNORECASE

)

# =====================================
# LOAD MODEL ONLY ONCE
# =====================================

def load_model():

    global classifier

    if classifier is None:

        print("Loading AI model...")

        classifier = pipeline(

            "zero-shot-classification",

            model=(
                "MoritzLaurer/"
                "deberta-v3-base-zeroshot-v1.1-all-33"
            ),

            device=DEVICE

        )

        print("AI model ready.")

    return classifier

# =====================================
# SELECT RELEVANT TEXT
# =====================================

def prepare_segments(text):

    segments = re.split(

        r"\n+|(?<=[.!?])\s+",

        text

    )

    cleaned = []

    seen = set()

    for segment in segments:

        segment = " ".join(segment.split())

        if len(segment) < 20:

            continue

        segment = segment[:400]

        key = segment.lower()

        if key not in seen:

            seen.add(key)

            cleaned.append(segment)

    ranked = sorted(

        cleaned,

        key=lambda segment: len(

            PRIORITY_WORDS.findall(segment)

        ),

        reverse=True

    )

    # Reserve some coverage for content
    # without predefined priority words.

    selected = ranked[:6]

    remaining = [

        segment for segment in cleaned

        if segment not in selected

    ]

    if remaining:

        selected.append(remaining[0])

    if len(remaining) > 1:

        selected.append(remaining[-1])

    return selected[:MAX_SEGMENTS]

# =====================================
# BATCH AI CLASSIFICATION
# =====================================

@lru_cache(maxsize=32)
def classify_segments(segments):

    candidate_labels = list(LABELS.values())

    with model_lock:

        model = load_model()

        with torch.inference_mode():

            predictions = model(

                list(segments),

                candidate_labels,

                multi_label=False,

                batch_size=BATCH_SIZE

            )

    return predictions

# =====================================
# DARK PATTERN DETECTION
# =====================================

def detect_ai_patterns(text):

    segments = prepare_segments(text)

    if not segments:

        return []

    print(

        f"AI analyzing {len(segments)} "
        "selected text segments..."

    )

    predictions = classify_segments(
        tuple(segments)
    )

    reverse_labels = {

        value: key

        for key, value in LABELS.items()

    }

    results = []

    for segment, prediction in zip(

        segments,

        predictions

    ):

        label = prediction["labels"][0]

        score = float(
            prediction["scores"][0]
        )

        category = reverse_labels[label]

        if category == "Normal":

            continue

        if score < MIN_SCORE:

            continue

        results.append({

            "pattern": category,

            "evidence": segment,

            "source": "AI Text Analysis",

            "model_score": round(
                score * 100, 2
            ),

            "explanation": (

                "The language model identified "
                "this content as a potential "
                "dark pattern indicator. "
                "Manual verification is recommended."

            )

        })

    print("AI analysis completed.")

    return results