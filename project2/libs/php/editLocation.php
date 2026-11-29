<?php

header('Content-Type: application/json; charset=UTF-8');
$executionStartTime = microtime(true);

include("config.php");
// Grabbing the data sent from AJAX
$locationId = $_POST['id'];
$locationName = $_POST['locationName'];

// Updating the query


$query = $conn->prepare('UPDATE location SET name = ? WHERE id = ?');

if (!$query
    || !$query->bind_param("si", $locationName, $locationId)
    || !$query->execute()) {
    $output['status']['code'] = "400";
    $output['status']['name'] = "executed";
    $output['status']['description'] = "query failed";
    $output['data'] = [];

    mysqli_close($conn);

    echo json_encode($output);
    exit;
}

$output['status']['code'] = "200";
$output['status']['name'] = "ok";
$output['status']['description'] = "update success";
$output['status']['returnedIn'] = (microtime(true) - $executionStartTime) / 1000 . " ms";
$output['data'] = [];

$query->close();
mysqli_close($conn);

echo json_encode($output);
?>

