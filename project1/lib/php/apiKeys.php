<?php

// Configure these values in the PHP process environment, not in source control.
$openweatherKey = getenv('GAZETTEER_OPENWEATHER_KEY') ?: '';
$openExchangeKey = getenv('GAZETTEER_OPENEXCHANGE_KEY') ?: '';
$openCageKey = getenv('GAZETTEER_OPENCAGE_KEY') ?: '';
$appNinjaKey = getenv('GAZETTEER_API_NINJAS_KEY') ?: '';
$news = getenv('GAZETTEER_NEWSDATA_KEY') ?: '';
$geonameUser = getenv('GAZETTEER_GEONAMES_USER') ?: '';

function requireGazetteerConfiguration(array $services): void
{
    $missing = [];
    foreach ($services as $name => $value) {
        if (trim($value) === '') {
            $missing[] = $name;
        }
    }
    if ($missing === []) {
        return;
    }

    http_response_code(503);
    header('Content-Type: application/json; charset=UTF-8');
    echo json_encode([
        'status' => [
            'code' => '503',
            'name' => 'configuration unavailable',
            'description' => 'Missing server configuration: ' . implode(', ', $missing),
        ],
        'data' => null,
    ]);
    exit;
}
