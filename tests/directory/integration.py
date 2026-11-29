#!/usr/bin/env python3
"""Exercise Company Directory over HTTP against a disposable MariaDB database."""

import contextlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request


ROOT = Path(__file__).resolve().parents[2]
PHP = os.environ.get("PHP_BINARY") or shutil.which("php") or "php"
PERSON = {
    "id": "1",
    "firstName": "Changed",
    "lastName": "Example",
    "jobTitle": "Engineer",
    "email": "changed@example.test",
    "departmentID": "1",
}
WRITES = [
    ("insertLocation.php", {"name": "New test location"}),
    ("editLocation.php", {"id": "1", "locationName": "Changed test location"}),
    ("deleteLocationByID.php", {"id": "1"}),
    ("insertDepartment.php", {"name": "New test department", "locationID": "1"}),
    ("editDepartment.php", {"id": "1", "name": "Changed test department", "locationID": "1"}),
    ("deleteDepartmentByID.php", {"id": "1"}),
    ("insertPersonnel.php", PERSON),
    ("editPersonnel.php", PERSON),
    ("deletePersonnel.php", {"id": "1"}),
]
PREPARED = [(name, params, "POST") for name, params in WRITES] + [
    ("getLocationByID.php", {"id": "1"}, "POST"),
    ("getDepartmentByID.php", {"id": "1"}, "POST"),
    ("getPersonnelByID.php", {"id": "1"}, "POST"),
    ("filterPersonnelByDepartment.php", {"id": "1"}, "GET"),
    ("filterPersonnelByLocation.php", {"id": "1"}, "GET"),
    ("searchAll.php", {"txt": "Example"}, "GET"),
    ("SearchAll.php", {"txt": "Example"}, "POST"),
    ("checkDepartmentDependencies.php", {"id": "1"}, "POST"),
    ("checkLocationDependencies.php", {"id": "1"}, "POST"),
]
ALL_ENDPOINTS = PREPARED + [
    ("getAll.php", {}, "GET"),
    ("getAllDepartments.php", {}, "GET"),
    ("getAllLocation.php", {}, "GET"),
]


def fixture(action):
    result = subprocess.run(
        [PHP, str(ROOT / "tests/directory/database_fixture.php"), action],
        check=True, capture_output=True, text=True,
    )
    return json.loads(result.stdout)


@contextlib.contextmanager
def server(env=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(
            [PHP, "-d", "display_errors=1", "-d", "log_errors=0",
             "-S", f"127.0.0.1:{port}", "-t", str(ROOT)],
            env=env, stdout=log, stderr=log,
        )
        try:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("The PHP test server exited before becoming ready.")
                try:
                    with socket.create_connection(("127.0.0.1", port), 0.1):
                        break
                except OSError:
                    time.sleep(0.02)
            else:
                raise RuntimeError("The PHP test server did not become ready.")
            yield f"http://127.0.0.1:{port}"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


class DirectoryIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("DIRECTORY_DB_NAME") != "directory_test":
            raise RuntimeError("Set DIRECTORY_DB_NAME=directory_test for this destructive test fixture.")
        fixture("reset")
        cls.server_context = server()
        cls.base = cls.server_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.server_context.__exit__(None, None, None)

    def setUp(self):
        fixture("reset")

    def request(self, endpoint, params=None, method="POST", base=None):
        encoded = urllib.parse.urlencode(params or {}).encode()
        url = (base or self.base) + "/project2/libs/php/" + endpoint
        if method == "GET" and encoded:
            url += "?" + encoded.decode()
        request = urllib.request.Request(
            url, data=encoded if method == "POST" else None, method=method,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 200, endpoint)
            self.assertIn("application/json", response.headers.get("Content-Type", ""), endpoint)
            try:
                return json.loads(response.read())
            except json.JSONDecodeError:
                self.fail(f"{endpoint} returned a non-JSON response.")

    def assert_success(self, body, description="success"):
        self.assertEqual(body["status"]["code"], "200")
        self.assertEqual(body["status"]["name"], "ok")
        self.assertEqual(body["status"]["description"], description)

    def assert_query_failure(self, body, description="query failed"):
        self.assertEqual(body["status"], {
            "code": "400", "name": "executed", "description": description,
        })
        self.assertEqual(body["data"], [])

    def test_crud_preserves_values_and_response_shapes(self):
        location_name = "Research & O'Connor"
        self.assert_success(self.request("insertLocation.php", {"name": location_name}))
        locations = self.request("getAllLocation.php", method="GET")
        self.assert_success(locations)
        location = next(row for row in locations["data"] if row["name"] == location_name)
        location_id = str(location["id"])
        self.assert_success(self.request("insertDepartment.php", {"name": "Test Operations", "locationID": location_id}))
        departments = self.request("getAllDepartments.php", method="GET")
        department = next(row for row in departments["data"] if row["name"] == "Test Operations")
        department_id = str(department["id"])
        person = dict(PERSON, firstName="Sam", departmentID=department_id)
        self.assert_success(self.request("insertPersonnel.php", person))
        records = self.request("getAll.php", method="GET")
        self.assert_success(records)
        created = next(row for row in records["data"] if row["firstName"] == "Sam")
        person_id = str(created["id"])

        self.assert_success(self.request("editLocation.php", {"id": location_id, "locationName": "Test West"}), "update success")
        self.assert_success(self.request("editDepartment.php", {"id": department_id, "name": "Test Support", "locationID": location_id}), "update success")
        self.assert_success(self.request("editPersonnel.php", dict(person, id=person_id, firstName="Taylor")), "update success")
        selected = self.request("getPersonnelByID.php", {"id": person_id})
        self.assert_success(selected)
        self.assertEqual(set(selected["data"]), {"personnel", "department"})
        self.assertEqual(selected["data"]["personnel"][0]["firstName"], "Taylor")
        self.assertEqual(str(selected["data"]["personnel"][0]["departmentID"]), department_id)
        selected_department = self.request("getDepartmentByID.php", {"id": department_id})
        self.assertEqual(selected_department["data"]["department"][0]["name"], "Test Support")
        self.assertEqual(set(selected_department["data"]), {"department", "location"})
        selected_location = self.request("getLocationByID.php", {"id": location_id})
        self.assertEqual(selected_location["data"][0]["name"], "Test West")

        for endpoint, record_id in [
            ("deletePersonnel.php", person_id),
            ("deleteDepartmentByID.php", department_id),
            ("deleteLocationByID.php", location_id),
        ]:
            deleted = self.request(endpoint, {"id": record_id})
            self.assert_success(deleted)
            self.assertEqual(deleted["data"], [])
        self.assertEqual(len(self.request("getAll.php", method="GET")["data"]), 1)

    def test_search_filters_and_dependency_contracts(self):
        for endpoint, params, method in PREPARED:
            if endpoint.startswith(("search", "Search", "filter")):
                with self.subTest(endpoint=endpoint):
                    result = self.request(endpoint, params, method)
                    self.assert_success(result)
                    self.assertEqual(len(result["data"]["found"]), 1)
                    self.assertEqual(result["data"]["found"][0]["lastName"], "Example")
        for endpoint in ["checkDepartmentDependencies.php", "checkLocationDependencies.php"]:
            result = self.request(endpoint, {"id": "1"})
            self.assertTrue(result["hasDependencies"])
            self.assertEqual(int(result["dependencies"]), 1)
            self.assertEqual(len(result["data"]), 1)
        result = self.request("checkDepartmentDependencies.php", {"id": "2"})
        self.assertEqual(result, {"hasDependencies": False})
        self.assertEqual(self.request("getLocationByID.php", {"id": "999"})["data"], [])

    def test_all_prepared_endpoints_return_json_when_prepare_fails(self):
        fixture("drop-schema")
        for endpoint, params, method in PREPARED:
            with self.subTest(endpoint=endpoint):
                description = "error checking dependencies" if endpoint.startswith("check") else "query failed"
                self.assert_query_failure(self.request(endpoint, params, method), description)

    def test_secondary_queries_fail_without_partial_success(self):
        for endpoint, action in [
            ("getPersonnelByID.php", "drop-department"),
            ("checkDepartmentDependencies.php", "drop-department"),
            ("getDepartmentByID.php", "drop-location"),
            ("checkLocationDependencies.php", "drop-location"),
        ]:
            with self.subTest(endpoint=endpoint):
                fixture("reset")
                fixture(action)
                self.assert_query_failure(self.request(endpoint, {"id": "1"}))

    def test_failed_execute_never_reports_success_or_changes_records(self):
        before = fixture("snapshot")
        fixture("reject-writes")
        for endpoint, params in WRITES:
            with self.subTest(endpoint=endpoint):
                self.assert_query_failure(self.request(endpoint, params))
        self.assertEqual(fixture("snapshot"), before)

    def test_connection_failures_use_the_existing_unavailable_contract(self):
        # Reserve a port without listening so the test cannot reach a database.
        with socket.socket() as reserved:
            reserved.bind(("127.0.0.1", 0))
            env = os.environ.copy()
            env["DIRECTORY_DB_HOST"] = "127.0.0.1"
            env["DIRECTORY_DB_PORT"] = str(reserved.getsockname()[1])
            env.pop("DIRECTORY_DB_SOCKET", None)
            with server(env) as base:
                for endpoint, params, method in ALL_ENDPOINTS:
                    with self.subTest(endpoint=endpoint):
                        result = self.request(endpoint, params, method, base)
                        self.assertEqual(result["status"]["code"], "300")
                        self.assertEqual(result["status"]["name"], "failure")
                        self.assertEqual(result["status"]["description"], "database unavailable")
                        self.assertEqual(result["data"], [])

    def test_missing_or_invalid_configuration_fails_before_querying(self):
        for missing, port in [("DIRECTORY_DB_USER", None), ("DIRECTORY_DB_PASSWORD", None),
                              ("DIRECTORY_DB_NAME", None), (None, "65536")]:
            env = os.environ.copy()
            if missing:
                env.pop(missing, None)
            if port:
                env["DIRECTORY_DB_PORT"] = port
            with self.subTest(missing=missing, invalid_port=port), server(env) as base:
                result = self.request("getAll.php", method="GET", base=base)
                self.assertEqual(result["status"]["code"], "300")
                self.assertEqual(result["status"]["description"], "database unavailable")
                self.assertEqual(result["data"], [])

    def test_fixture_cannot_be_run_over_http(self):
        before = fixture("snapshot")
        with self.assertRaises(urllib.error.HTTPError) as result:
            urllib.request.urlopen(self.base + "/tests/directory/database_fixture.php", timeout=5)
        self.assertEqual(result.exception.code, 404)
        self.assertEqual(fixture("snapshot"), before)

    def test_fixture_refuses_any_other_database_name(self):
        env = dict(os.environ, DIRECTORY_DB_NAME="companydirectory")
        result = subprocess.run(
            [PHP, str(ROOT / "tests/directory/database_fixture.php"), "reset"],
            env=env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "Refusing to modify a database other than directory_test.\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
