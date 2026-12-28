import unittest

from abu_ali_tax.validation import is_valid_sa_vat_number, normalize_sa_vat_number, validate_sa_vat_number


class TestSaVatNumber(unittest.TestCase):
    def test_valid_number(self):
        self.assertTrue(is_valid_sa_vat_number("310055501200003"))

    def test_arabic_indic_digits_are_normalized(self):
        # ٣١٠٠٥٥٥٠١٢٠٠٠٠٣  (Arabic-Indic digits of 310055501200003)
        arabic = "٣١٠٠٥٥٥٠١٢٠٠٠٠٣"
        self.assertEqual(normalize_sa_vat_number(arabic), "310055501200003")
        self.assertTrue(is_valid_sa_vat_number(arabic))

    def test_spaces_and_dashes_stripped(self):
        self.assertTrue(is_valid_sa_vat_number("3100 5550 1200 003"))
        self.assertTrue(is_valid_sa_vat_number("3100-5550-1200-003"))

    def test_too_short_rejected(self):
        result = validate_sa_vat_number("31005550120003")  # 14 digits
        self.assertFalse(result.valid)
        self.assertTrue(any("length" in e for e in result.errors))

    def test_must_start_and_end_with_3(self):
        self.assertFalse(is_valid_sa_vat_number("210055501200003"))
        self.assertFalse(is_valid_sa_vat_number("310055501200001"))
        # The 10-digit unified/CR number typed into the VAT field
        self.assertFalse(is_valid_sa_vat_number("7001234567"))

    def test_non_numeric_and_missing(self):
        self.assertFalse(is_valid_sa_vat_number("31005550120000A"))
        self.assertFalse(is_valid_sa_vat_number(None))
        self.assertFalse(is_valid_sa_vat_number(""))
        self.assertEqual(validate_sa_vat_number(None).errors[0].startswith("missing"), True)

    def test_format_only_is_explicit(self):
        # No official check-digit algorithm exists: the API must say so.
        self.assertTrue(validate_sa_vat_number("310055501200003").format_only)


if __name__ == "__main__":
    unittest.main()
