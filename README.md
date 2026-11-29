# Early web projects

This repository contains three standalone web projects by Mukhtar Abdussalam. It is a historical portfolio repository with a JavaScript frontend and PHP endpoints.

| Project | Entry point | What it does |
| --- | --- | --- |
| Gazetteer | [project1/index.html](project1/index.html) | Country information, maps, weather, news, exchange rates, cities and airports using external services. |
| Company Directory | [project2/index.html](project2/index.html) | Search and filter personnel, departments and locations, with create, update, delete and dependency-check requests. |
| API exercises | [task/index.html](task/index.html) | Small country, ocean and timezone API exercises. |

These applications need a PHP server. Opening the HTML from disk or serving it with a static-only host will not run the backend.

## Company Directory

### Requirements

- PHP with MySQLi and mysqlnd. The regression workflow covers PHP 8.3 and 8.4.
- MariaDB or MySQL. The integration tests run against MariaDB 11.8.
- Python 3 for the regression tests.

### Local setup

Create a local database named companydirectory and a database user with access to it. Import the schema:

    mariadb -u directory_app -p companydirectory < project2/libs/sql/companydirectory.sql

The SQL file contains table definitions only. Add demonstration records through the application. The automated tests create their own synthetic records.

Set these values in the PHP process environment:

| Variable | Required | Default or purpose |
| --- | --- | --- |
| DIRECTORY_DB_HOST | No | 127.0.0.1 |
| DIRECTORY_DB_PORT | No | 3306 |
| DIRECTORY_DB_SOCKET | No | Optional local database socket |
| DIRECTORY_DB_USER | Yes | Database account |
| DIRECTORY_DB_PASSWORD | Yes | Database password; an explicitly empty value is accepted for an isolated local test database |
| DIRECTORY_DB_NAME | Yes | Database name |

For a local PHP development server, configure the variables in your shell and then run:

    php -S 127.0.0.1:8080 -t .

Open http://127.0.0.1:8080/project2/. PHP does not automatically load .env files in this repository.

**Configuration change for existing installations:** the tracked database credentials have been removed. Configure DIRECTORY_DB_* in the actual PHP-FPM, Apache or hosting process environment before deploying this revision. A missing setting or unavailable connection returns the existing database-unavailable JSON response.

### Response compatibility

The application keeps its existing JSON status codes: "200" for successful operations, "300" for an unavailable database and "400" for a query failure. These are application codes inside the JSON body; the Directory endpoints continue to use HTTP 200. The dependency-check endpoints retain their existing hasDependencies response shape.

Prepared statements now check preparation, parameter binding and execution before returning success. Failed writes return a query-failed response without database diagnostics. This change preserves the current frontend contract.

The Directory has no authentication layer. The dependency-check UI is not a substitute for server-side access controls or transactional integrity. This maintenance change does not add either.

## Gazetteer configuration

Gazetteer needs PHP cURL and external provider accounts for its keyed features. Set the following variables in the PHP process environment:

| Variable | Service |
| --- | --- |
| GAZETTEER_OPENWEATHER_KEY | OpenWeather |
| GAZETTEER_OPENEXCHANGE_KEY | Open Exchange Rates |
| GAZETTEER_OPENCAGE_KEY | OpenCage |
| GAZETTEER_API_NINJAS_KEY | API Ninjas |
| GAZETTEER_NEWSDATA_KEY | NewsData.io |
| GAZETTEER_GEONAMES_USER | GeoNames username |

Each keyed endpoint checks only the configuration it needs. If a required value is missing, it returns HTTP 503 and a JSON configuration error before contacting a provider. The combined apiCalls.php endpoint needs Open Exchange Rates, GeoNames, OpenWeather and API Ninjas settings together.

The current source no longer contains the credential literals from apiKeys.php. If those historical provider keys were live, the account owner must revoke or rotate them at the provider. Removing values from the current branch does not invalidate them or remove them from Git history. The GeoNames setting is an account username, not an API secret. Provider connectivity and current API plans are not verified by the tests.

## Tests

### PHP syntax

    find project1 project2 task tests -name '*.php' -print0 | xargs -0 -n1 php -l

### Gazetteer configuration guards

    python3 tests/gazetteer/configuration.py

These tests disable cURL entry points, use no provider credentials and make no external API requests.

### Directory database and HTTP regression

Point DIRECTORY_DB_* at a disposable local database, with DIRECTORY_DB_NAME set to exactly directory_test, then run:

    python3 tests/directory/integration.py

PHP_BINARY may be set if PHP is not on PATH. The test account needs permission to create directory_test, its tables and temporary triggers. The fixture refuses any other database name and refuses HTTP execution. It recreates the three Directory tables and must never be pointed at a database containing records you want to keep.

The suite starts a local PHP server and checks successful CRUD, search/filter and dependency responses. It also tests failed statement preparation, rejected INSERT/UPDATE/DELETE operations, secondary-query failures, missing configuration and connection failure. Rejected writes are checked against a before-and-after database snapshot.

The GitHub Actions workflow runs syntax checks and both suites with a disposable MariaDB service. It does not deploy any application.

## Maintenance scope

The current maintenance patch focuses on Company Directory database failure handling, removal of committed configuration values, documentation and regression tests. Gazetteer and the API exercises retain their historical application code. This repository has no automatic Hostinger deployment.
