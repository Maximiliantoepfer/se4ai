from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
from presidio_analyzer.nlp_engine import SpacyNlpEngine
from presidio_analyzer.predefined_recognizers import (
    EmailRecognizer,
    PhoneRecognizer,
    SpacyRecognizer,
)
from presidio_anonymizer import AnonymizerEngine

STUDENT_ID = Pattern(
    "Matrikelnummer",
    r"\b(?:matrikelnummer|matr(?:ikel)?\.?[\s-]*nr\.?)\s*[:#-]?\s*\d+\b",
    1.0,
)


class Anonymizer:
    def __init__(self):
        registry = RecognizerRegistry(
            supported_languages=["de"],
            recognizers=[
                SpacyRecognizer(supported_language="de", supported_entities=["PERSON"]),
                PhoneRecognizer(supported_language="de", supported_regions=["DE"]),
                # Use Presidio's email pattern without downloading a public suffix list.
                PatternRecognizer(
                    supported_language="de",
                    supported_entity="EMAIL_ADDRESS",
                    patterns=EmailRecognizer.PATTERNS,
                ),
                PatternRecognizer(
                    supported_language="de",
                    supported_entity="STUDENT_ID",
                    patterns=[STUDENT_ID],
                ),
            ],
        )
        self.analyzer = AnalyzerEngine(
            registry=registry,
            supported_languages=["de"],
            nlp_engine=SpacyNlpEngine(
                models=[{"lang_code": "de", "model_name": "de_core_news_sm"}]
            ),
        )
        self.anonymizer = AnonymizerEngine()

    def anonymize(self, text: str) -> str:
        results = self.analyzer.analyze(text=text, language="de")
        return self.anonymizer.anonymize(text=text, analyzer_results=results).text
