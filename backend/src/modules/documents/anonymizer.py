from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
from presidio_analyzer.nlp_engine import SpacyNlpEngine
from presidio_analyzer.predefined_recognizers import (
    EmailRecognizer,
    PhoneRecognizer,
    SpacyRecognizer,
)
from presidio_anonymizer import AnonymizerEngine

LANGUAGES = ["de", "en"]
STUDENT_ID = Pattern(
    "Student ID",
    r"\b(?:matrikelnummer|matr(?:ikel)?\.?[\s-]*nr\.?|student[\s-]+id|matriculation\s+number)"
    r"\s*[:#-]?\s*\d+\b",
    1.0,
)


class Anonymizer:
    def __init__(self):
        registry = RecognizerRegistry(
            supported_languages=LANGUAGES,
            recognizers=[
                SpacyRecognizer(supported_language="de", supported_entities=["PERSON"]),
                SpacyRecognizer(supported_language="en", supported_entities=["PERSON"]),
                # Run the shared phone, email and student ID rules only once.
                PhoneRecognizer(supported_language="de", supported_regions=["DE", "GB", "US"]),
                # Prefer exact email matches over names, without a domain lookup.
                PatternRecognizer(
                    supported_language="de",
                    supported_entity="EMAIL_ADDRESS",
                    patterns=[Pattern(p.name, p.regex, 1.0) for p in EmailRecognizer.PATTERNS],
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
            supported_languages=LANGUAGES,
            nlp_engine=SpacyNlpEngine(
                models=[
                    {"lang_code": "de", "model_name": "de_core_news_sm"},
                    {"lang_code": "en", "model_name": "en_core_web_sm"},
                ]
            ),
        )
        self.anonymizer = AnonymizerEngine()

    def anonymize(self, text: str) -> str:
        results = []
        for language in LANGUAGES:
            results.extend(self.analyzer.analyze(text=text, language=language))
        return self.anonymizer.anonymize(text=text, analyzer_results=results).text
