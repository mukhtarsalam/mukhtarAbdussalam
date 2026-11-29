<?php

// This script changes only the disposable directory_test database.
if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

if (getenv('DIRECTORY_DB_NAME') !== 'directory_test') {
    fwrite(STDERR, "Refusing to modify a database other than directory_test.\n");
    exit(1);
}

mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);

try {
    $conn = new mysqli(
        getenv('DIRECTORY_DB_HOST') ?: '127.0.0.1',
        getenv('DIRECTORY_DB_USER'),
        getenv('DIRECTORY_DB_PASSWORD'),
        '',
        (int) (getenv('DIRECTORY_DB_PORT') ?: '3306')
    );
    $conn->query('CREATE DATABASE IF NOT EXISTS directory_test CHARACTER SET utf8mb4');
    $conn->select_db('directory_test');
    $conn->set_charset('utf8mb4');
    $action = $argv[1] ?? '';

    if ($action === 'reset') {
        $conn->query('DROP TABLE IF EXISTS personnel, department, location');
        $schema = file_get_contents(__DIR__ . '/../../project2/libs/sql/companydirectory.sql');
        $conn->multi_query($schema);
        do {
            $result = $conn->store_result();
            if ($result) {
                $result->free();
            }
        } while ($conn->more_results() && $conn->next_result());
        $conn->query("INSERT INTO location (id, name) VALUES (1, 'Test North'), (2, 'Test South')");
        $conn->query("INSERT INTO department (id, name, locationID) VALUES (1, 'Test Engineering', 1), (2, 'Test Finance', 2)");
        $conn->query("INSERT INTO personnel (id, firstName, lastName, jobTitle, email, departmentID) VALUES (1, 'Alex', 'Example', 'Developer', 'alex@example.test', 1)");
    } elseif ($action === 'drop-schema') {
        $conn->query('DROP TABLE IF EXISTS personnel, department, location');
    } elseif ($action === 'drop-department') {
        $conn->query('DROP TABLE department');
    } elseif ($action === 'drop-location') {
        $conn->query('DROP TABLE location');
    } elseif ($action === 'reject-writes') {
        foreach (['location', 'department', 'personnel'] as $table) {
            foreach (['INSERT', 'UPDATE', 'DELETE'] as $operation) {
                $trigger = 'reject_' . $table . '_' . strtolower($operation);
                $conn->query("CREATE TRIGGER $trigger BEFORE $operation ON $table FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'intentional test rejection'");
            }
        }
    } elseif ($action === 'snapshot') {
        $tables = [];
        foreach (['location', 'department', 'personnel'] as $table) {
            $tables[$table] = $conn->query("SELECT * FROM $table ORDER BY id")->fetch_all(MYSQLI_ASSOC);
        }
        echo json_encode($tables);
        $conn->close();
        exit;
    } else {
        fwrite(STDERR, "Unknown fixture operation.\n");
        exit(1);
    }

    $conn->close();
    echo "{\"ok\":true}\n";
} catch (Throwable $error) {
    // Do not print connection credentials or database error text.
    fwrite(STDERR, "Database fixture failed. Check the disposable database configuration.\n");
    exit(1);
}
