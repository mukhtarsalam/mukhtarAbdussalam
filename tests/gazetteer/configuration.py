#!/usr/bin/env python3
"""Check missing API configuration without allowing any provider requests."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
PHP = os.environ.get("PHP_BINARY") or shutil.which("php") or "php"
SETTINGS = [
    "GAZETTEER_OPENWEATHER_KEY",
    "GAZETTEER_OPENEXCHANGE_KEY",
    "GAZETTEER_OPENCAGE_KEY",
    "GAZETTEER_API_NINJAS_KEY",
    "GAZETTEER_NEWSDATA_KEY",
    "GAZETTEER_GEONAMES_USER",
]


def run_php(code, env, *args):
    return subprocess.run(
        [PHP, "-d", "display_errors=1", "-d", "log_errors=0",
         "-d", "disable_functions=curl_init,curl_exec,curl_multi_init,curl_multi_exec",
         "-r", code, *args],
        env=env, capture_output=True, text=True, check=True,
    )


class GazetteerConfiguration(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.copy()
        for name in SETTINGS:
            self.env.pop(name, None)

    def endpoint(self, name, env=None):
        # Outbound cURL entry points are disabled even if a guard regresses.
        result = run_php(
            'register_shutdown_function(function () { fwrite(STDERR, "HTTP_STATUS=" . http_response_code()); }); '
            'include $argv[1];',
            env or self.env, str(ROOT / "project1/lib/php" / name),
        )
        self.assertEqual(result.stderr, "HTTP_STATUS=503")
        body = json.loads(result.stdout)
        self.assertEqual(body["status"]["code"], "503")
        self.assertEqual(body["status"]["name"], "configuration unavailable")
        self.assertIsNone(body["data"])
        return body

    def test_each_keyed_endpoint_stops_before_provider_calls(self):
        for name, service in [
            ("airports.php", "API Ninjas"),
            ("cities.php", "API Ninjas"),
            ("getCountry.php", "OpenCage"),
            ("getCountryInfo.php", "OpenCage"),
            ("getExchangeRate.php", "Open Exchange Rates"),
            ("getNews.php", "NewsData.io"),
            ("getWeather.php", "OpenWeather"),
            ("apiCalls.php", "GeoNames"),
        ]:
            with self.subTest(endpoint=name):
                self.assertIn(service, self.endpoint(name)["status"]["description"])

    def test_combined_endpoint_rejects_a_partially_configured_request(self):
        env = dict(self.env, **{name: "test-placeholder" for name in SETTINGS})
        env.pop("GAZETTEER_GEONAMES_USER")
        self.assertEqual(
            self.endpoint("apiCalls.php", env)["status"]["description"],
            "Missing server configuration: GeoNames",
        )

    def test_values_come_from_environment_and_unrelated_keys_are_optional(self):
        env = dict(self.env, GAZETTEER_OPENWEATHER_KEY="test-placeholder")
        result = run_php(
            'include $argv[1]; '
            'if ($openweatherKey !== getenv("GAZETTEER_OPENWEATHER_KEY")) { exit(1); } '
            'requireGazetteerConfiguration(["OpenWeather" => $openweatherKey]); '
            'echo json_encode(["configured" => true]);',
            env, str(ROOT / "project1/lib/php/apiKeys.php"),
        )
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout), {"configured": True})


if __name__ == "__main__":
    unittest.main(verbosity=2)
