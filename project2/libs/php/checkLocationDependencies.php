<?php

header('Content-Type: application/json; charset=UTF-8');
$executionStartTime = microtime(true);

include("config.php");

// Checking if the Location has dependencies
$checkDependenciesQuery = $conn->prepare('SELECT COUNT(*) FROM department WHERE locationID = ?');
if (!$checkDependenciesQuery
    || !$checkDependenciesQuery->bind_param("i", $_REQUEST['id'])
    || !$checkDependenciesQuery->execute()) {
    $output['status']['code'] = "400";
    $output['status']['name'] = "executed";
    $output['status']['description'] = "error checking dependencies";
    $output['data'] = [];

    mysqli_close($conn);
    echo json_encode($output);
    exit;
}

$result = $checkDependenciesQuery->get_result();
$row = $result->fetch_assoc();
$query = $conn->prepare('SELECT id, name  FROM location WHERE id =  ?');

	if (!$query
	    || !$query->bind_param("i", $_POST['id'])
	    || !$query->execute()) {

		$output['status']['code'] = "400";
		$output['status']['name'] = "executed";
		$output['status']['description'] = "query failed";	
		$output['data'] = [];

		echo json_encode($output); 
	
		mysqli_close($conn);
		exit;

	}

	$result = $query->get_result();

   	$location = [];

	while ($locationRow = mysqli_fetch_assoc($result)) {

		array_push($location, $locationRow);

	}

if ($row['COUNT(*)'] > 0) {
    $output['hasDependencies'] = true;
    $output['dependencies'] = $row['COUNT(*)'];
    $output['data'] = $location;
} else {
    $output['hasDependencies'] = false;
}

mysqli_close($conn);

echo json_encode($output);

?>
