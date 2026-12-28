def test_anonymize_personal_data(anonymizer):
    german = "Max Mustermann\nmax.mustermann@example.org\n+49 30 12345678\nMatrikelnummer: 1234567"
    english = "John Smith\njohn.smith@example.org\n+1 202 555 0142\nStudent ID: 1234567"
    expected = "<STUDENT>\n<EMAIL_ADDRESS>\n<PHONE_NUMBER>\n<STUDENT_ID>"
    assert anonymizer.anonymize(german, "Max Mustermann") == expected
    assert anonymizer.anonymize(english, "John Smith") == expected
    assert anonymizer.anonymize("Matriculation Number: 7654321") == "<STUDENT_ID>"
    assert anonymizer.anonymize("1234567 Messwerte") == "1234567 Messwerte"


def test_optional_student_name(anonymizer):
    text = "Max Mustermann zitiert Jane Doe zu Automation Bias."
    assert anonymizer.anonymize(text) == text
    expected = "<STUDENT> zitiert Jane Doe zu Automation Bias."
    assert anonymizer.anonymize(text, "max mustermann") == expected
