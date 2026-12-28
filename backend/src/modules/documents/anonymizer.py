import re

from presidio_analyzer import Pattern, PatternRecognizer, RecognizerResult
from presidio_analyzer.predefined_recognizers import EmailRecognizer, PhoneRecognizer
from presidio_anonymizer import AnonymizerEngine

STUDENT_ID = Pattern(
    "Student ID",
    r"\b(?:matrikelnummer|matr(?:ikel)?\.?[\s-]*nr\.?|student[\s-]+id|matriculation\s+number)"
    r"\s*[:#-]?\s*\d+\b",
    1.0,
)


class Anonymizer:
    def __init__(self):
        self.recognizers = [
            PhoneRecognizer(supported_regions=["DE", "GB", "US"]),
            # Use the email pattern without a domain lookup.
            PatternRecognizer(supported_entity="EMAIL_ADDRESS", patterns=EmailRecognizer.PATTERNS),
            PatternRecognizer(supported_entity="STUDENT_ID", patterns=[STUDENT_ID]),
        ]
        self.anonymizer = AnonymizerEngine()

    def anonymize(self, text: str, student_name: str | None = None) -> str:
        results = []
        for recognizer in self.recognizers:
            results.extend(recognizer.analyze(text, recognizer.supported_entities))

        name = r"\s+".join(map(re.escape, (student_name or "").split()))
        if name:
            for match in re.finditer(rf"(?<!\w){name}(?!\w)", text, re.IGNORECASE):
                results.append(RecognizerResult("STUDENT", match.start(), match.end(), 1.0))
        return self.anonymizer.anonymize(text=text, analyzer_results=results).text
