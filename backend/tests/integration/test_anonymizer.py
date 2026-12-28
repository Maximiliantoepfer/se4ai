def test_anonymize_personal_data(anonymizer):
    text = "Max Mustermann\nmax.mustermann@example.org\n+49 30 12345678\nMatrikelnummer: 1234567"
    assert anonymizer.anonymize(text) == "<PERSON>\n<EMAIL_ADDRESS>\n<PHONE_NUMBER>\n<STUDENT_ID>"


def test_preserve_scientific_text(anonymizer):
    text = "Die Stichprobe umfasst 1234567 Messwerte aus dem Jahr 2024."
    assert anonymizer.anonymize(text) == text
