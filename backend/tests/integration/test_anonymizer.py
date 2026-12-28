def test_anonymize_personal_data(anonymizer):
    german = "Max Mustermann\nmax.mustermann@example.org\n+49 30 12345678\nMatrikelnummer: 1234567"
    english = "John Smith\njohn.smith@example.org\n+1 202 555 0142\nStudent ID: 1234567"
    expected = "<PERSON>\n<EMAIL_ADDRESS>\n<PHONE_NUMBER>\n<STUDENT_ID>"
    assert anonymizer.anonymize(german) == expected
    assert anonymizer.anonymize(english) == expected
    assert anonymizer.anonymize("john.smith@example.org") == "<EMAIL_ADDRESS>"
    assert anonymizer.anonymize("Matriculation Number: 7654321") == "<STUDENT_ID>"


def test_preserve_scientific_text(anonymizer):
    text = "Die Stichprobe umfasst 1234567 Messwerte aus dem Jahr 2024."
    assert anonymizer.anonymize(text) == text
