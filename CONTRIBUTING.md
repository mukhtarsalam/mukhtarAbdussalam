# Contributing

Keep changes focused on one application or a clearly described shared maintenance issue.

## Before changing an endpoint

- Read the JavaScript caller and preserve the existing JSON response contract unless the frontend change is included.
- Check both successful and failed database operations. A prepared statement object does not mean execution succeeded.
- Keep user input in bound parameters.
- Return useful application errors without exposing database credentials, SQL diagnostics or provider keys.

## Configuration and sample data

Configure database credentials and Gazetteer provider settings through the PHP process environment. Do not commit real credentials, personnel records or contact lists. The committed Directory SQL file is schema only; test records belong in the guarded fixture and must be clearly synthetic.

If a committed credential may have been live, tell the account owner so it can be revoked or rotated. Do not rewrite shared Git history without coordinating that separately.

## Validation

Run PHP syntax checks and the Gazetteer configuration suite:

    find project1 project2 task tests -name '*.php' -print0 | xargs -0 -n1 php -l
    python3 tests/gazetteer/configuration.py

For Directory changes, run the integration suite against a disposable database named directory_test:

    python3 tests/directory/integration.py

See the README for environment settings. The fixture recreates the Directory tables and uses temporary triggers to reject writes. It must remain CLI-only and must refuse any database name other than directory_test.

## Pull requests

Explain the problem, the changed behavior, the response contracts affected and the tests run. Mention any configuration change required by an existing installation. Keep deployment separate from source changes; the test workflow does not publish to hosting.
