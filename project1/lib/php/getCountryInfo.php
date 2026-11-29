<?php
include_once('apiKeys.php');
requireGazetteerConfiguration(['OpenCage' => $openCageKey]);
	$executionStartTime = microtime(true);

    $url='https://api.opencagedata.com/geocode/v1/json?countrycode='. $_REQUEST['countryCode']  .'&pretty=1&key='.$openCageKey.'&q=' . $_REQUEST['userCountry'] ;
	$ch = curl_init();
	curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
	curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
	curl_setopt($ch, CURLOPT_URL,$url);

	$result=curl_exec($ch);

	curl_close($ch);

	$decode = json_decode($result,true);	

	$output['status']['code'] = "200";
	$output['status']['name'] = "ok";
	$output['status']['description'] = "success";
	$output['status']['returnedIn'] = intval((microtime(true) - $executionStartTime) * 1000) . " ms";
	$output['data'] = $decode;
	
	header('Content-Type: application/json; charset=UTF-8');

	echo json_encode($output); 

?>