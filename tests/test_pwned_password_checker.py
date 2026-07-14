import unittest
from unittest.mock import patch

import pwned_password_checker as checker


class HashingTests(unittest.TestCase):
    def test_hash_password_uses_uppercase_sha1(self):
        self.assertEqual(
            checker.hash_password("password"),
            "5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8",
        )

    def test_hash_password_encodes_unicode_as_utf8(self):
        self.assertEqual(
            checker.hash_password("pässwörd"),
            "F517DDF1D32A112FF1AD55C66D1B12CB38E7E8F7",
        )

    def test_split_sha1_returns_five_character_prefix(self):
        prefix, suffix = checker.split_sha1("password")

        self.assertEqual(prefix, "5BAA6")
        self.assertEqual(suffix, "1E4C9B93F3F0682250B6CF8331B7EE68FD8")


class RangeResponseTests(unittest.TestCase):
    TARGET_SUFFIX = "1E4C9B93F3F0682250B6CF8331B7EE68FD8"

    def test_parse_hash_range_returns_matching_count(self):
        response = (
            "00000000000000000000000000000000000:2\r\n"
            f"{self.TARGET_SUFFIX}:42\r\n"
        )

        self.assertEqual(checker.parse_hash_range(response, self.TARGET_SUFFIX), 42)

    def test_parse_hash_range_matches_suffix_case_insensitively(self):
        response = f"{self.TARGET_SUFFIX.lower()}:7\n"

        self.assertEqual(checker.parse_hash_range(response, self.TARGET_SUFFIX), 7)

    def test_parse_hash_range_returns_zero_when_suffix_is_absent(self):
        response = "00000000000000000000000000000000000:2\n"

        self.assertEqual(checker.parse_hash_range(response, self.TARGET_SUFFIX), 0)

    def test_parse_hash_range_accepts_padding_entries_with_zero_count(self):
        response = f"{self.TARGET_SUFFIX}:0\n"

        self.assertEqual(checker.parse_hash_range(response, self.TARGET_SUFFIX), 0)

    def test_parse_hash_range_rejects_malformed_external_response(self):
        with self.assertRaises(checker.HIBPError):
            checker.parse_hash_range("not-a-valid-line", self.TARGET_SUFFIX)

    def test_parse_hash_range_rejects_unreasonably_large_count(self):
        response = f"{self.TARGET_SUFFIX}:{'9' * 5_000}\n"

        with self.assertRaises(checker.HIBPError):
            checker.parse_hash_range(response, self.TARGET_SUFFIX)


class PasswordCheckTests(unittest.TestCase):
    def test_check_password_sends_only_five_character_prefix_to_fetcher(self):
        received_values = []
        prefix, suffix = checker.split_sha1("private password")

        def fake_fetcher(received_prefix):
            received_values.append(received_prefix)
            return f"{suffix}:123\n"

        count = checker.check_password("private password", fetcher=fake_fetcher)

        self.assertEqual(count, 123)
        self.assertEqual(received_values, [prefix])
        self.assertEqual(len(received_values[0]), 5)


class HttpClientTests(unittest.TestCase):
    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def read(self):
            return b"00000000000000000000000000000000000:0\r\n"

    @patch("pwned_password_checker.urlopen")
    def test_fetch_hash_range_uses_https_padding_user_agent_and_timeout(
        self, mock_urlopen
    ):
        mock_urlopen.return_value = self.FakeResponse()

        checker.fetch_hash_range("ABCDE")

        request = mock_urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url, "https://api.pwnedpasswords.com/range/ABCDE"
        )
        self.assertEqual(request.get_header("Add-padding"), "true")
        self.assertEqual(
            request.get_header("User-agent"), "hibp-k-anonymity-checker/1.0"
        )
        self.assertEqual(mock_urlopen.call_args.kwargs["timeout"], 10)

    @patch("pwned_password_checker.urlopen")
    def test_fetch_hash_range_rejects_invalid_prefix_before_network(self, mock_urlopen):
        with self.assertRaises(ValueError):
            checker.fetch_hash_range("../secret")

        mock_urlopen.assert_not_called()


class CliTests(unittest.TestCase):
    def test_run_cli_reports_pwned_count_without_echoing_password(self):
        messages = []

        exit_code = checker.run_cli(
            password_reader=lambda prompt: "do-not-print-me",
            output=messages.append,
            password_checker=lambda password: 12_345,
        )

        rendered = "\n".join(messages)
        self.assertEqual(exit_code, 0)
        self.assertIn("พบรหัสผ่านนี้ใน HIBP", rendered)
        self.assertIn("12,345", rendered)
        self.assertNotIn("do-not-print-me", rendered)

    def test_run_cli_reports_not_found_and_zero_count(self):
        messages = []

        exit_code = checker.run_cli(
            password_reader=lambda prompt: "unique-password",
            output=messages.append,
            password_checker=lambda password: 0,
        )

        rendered = "\n".join(messages)
        self.assertEqual(exit_code, 0)
        self.assertIn("ไม่พบรหัสผ่านนี้ใน HIBP", rendered)
        self.assertIn("0 ครั้ง", rendered)

    def test_run_cli_rejects_empty_password_without_calling_api(self):
        messages = []

        def api_must_not_be_called(password):
            self.fail("API must not be called for empty input")

        exit_code = checker.run_cli(
            password_reader=lambda prompt: "",
            output=messages.append,
            password_checker=api_must_not_be_called,
        )

        self.assertEqual(exit_code, 2)
        self.assertIn("รหัสผ่านต้องไม่เป็นค่าว่าง", "\n".join(messages))

    def test_run_cli_handles_api_error_without_exposing_details(self):
        messages = []

        def failing_checker(password):
            raise checker.HIBPError("internal network detail")

        exit_code = checker.run_cli(
            password_reader=lambda prompt: "secret",
            output=messages.append,
            password_checker=failing_checker,
        )

        rendered = "\n".join(messages)
        self.assertEqual(exit_code, 1)
        self.assertIn("ไม่สามารถตรวจสอบกับ HIBP ได้", rendered)
        self.assertNotIn("internal network detail", rendered)
        self.assertNotIn("secret", rendered)

    @patch("pwned_password_checker.run_cli")
    def test_main_show_password_option_uses_visible_input(self, mock_run_cli):
        mock_run_cli.return_value = 0

        checker.main(["--show-password"])

        password_reader = mock_run_cli.call_args.kwargs["password_reader"]
        self.assertIs(password_reader, input)

    @patch("pwned_password_checker.run_cli")
    def test_main_without_option_keeps_password_hidden(self, mock_run_cli):
        mock_run_cli.return_value = 0

        checker.main([])

        password_reader = mock_run_cli.call_args.kwargs["password_reader"]
        self.assertIs(password_reader, checker.getpass)


if __name__ == "__main__":
    unittest.main()
