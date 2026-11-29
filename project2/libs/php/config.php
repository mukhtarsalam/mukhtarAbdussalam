<?php

// Endpoints return their established JSON error envelope on database failures.
// Set this explicitly because PHP 8.1 changed MySQLi's default to exceptions.
mysqli_report(MYSQLI_REPORT_OFF);
$executionStartTime = $executionStartTime ?? microtime(true);

$databaseUnavailable = static function () use ($executionStartTime) {
    header('Content-Type: application/json; charset=UTF-8');
    echo json_encode([
        'status' => [
            'code' => '300',
            'name' => 'failure',
            'description' => 'database unavailable',
            'returnedIn' => (microtime(true) - $executionStartTime) / 1000 . ' ms',
        ],
        'data' => [],
    ]);
    exit;
};

$cd_host = getenv('DIRECTORY_DB_HOST') ?: '127.0.0.1';
$cd_port = getenv('DIRECTORY_DB_PORT');
if ($cd_port === false || $cd_port === '') {
    $cd_port = '3306';
}
$cd_socket = getenv('DIRECTORY_DB_SOCKET') ?: null;
$cd_user = getenv('DIRECTORY_DB_USER');
$cd_password = getenv('DIRECTORY_DB_PASSWORD');
$cd_dbname = getenv('DIRECTORY_DB_NAME');

if ($cd_user === false || $cd_user === ''
    || $cd_password === false
    || $cd_dbname === false || $cd_dbname === ''
    || preg_match('/\A[0-9]+\z/', $cd_port) !== 1 || (int) $cd_port < 1 || (int) $cd_port > 65535) {
    $databaseUnavailable();
}

// Do not send database diagnostics or credentials to the client.
$conn = @new mysqli($cd_host, $cd_user, $cd_password, $cd_dbname, (int) $cd_port, $cd_socket);

if ($conn->connect_errno) {
    $databaseUnavailable();
}

if (!$conn->set_charset('utf8mb4')) {
    $conn->close();
    $databaseUnavailable();
}
