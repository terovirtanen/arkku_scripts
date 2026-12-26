<?php
// API endpoint to start car charging for 1, 2 or 3 hours from now
// http get, query parameters:
// optional : hours=<1|2|3> (default 1)
// optional : power_charging=<true|false> (default false), false -> period_type solar (10A), true -> solar_max (16A)

$timezone = "Europe/Helsinki";
date_default_timezone_set($timezone);

header('Content-Type: application/json');

require_once __DIR__ . '/../config/database.php';

if ($_SERVER['REQUEST_METHOD'] !== 'GET') {
    http_response_code(405);
    echo json_encode(['error' => 'Method not allowed. Use GET']);
    exit;
}

$db = null;
try {
    $db = Database::getInstance();
} catch (Exception $e) {
    http_response_code(500);
    echo json_encode(['error' => 'Database connection failed']);
    exit;
}

$hours = $_GET['hours'] ?? 1;
$powerCharging = filter_var($_GET['power_charging'] ?? false, FILTER_VALIDATE_BOOLEAN);

if (!in_array((string)$hours, ['1', '2', '3'], true)) {
    http_response_code(400);
    echo json_encode(['error' => 'hours must be 1, 2 or 3']);
    exit;
}

$hours = (int)$hours;
$periodType = $powerCharging ? 'solar_max' : 'solar';

$start = new DateTime('now');
$start->setTime((int)$start->format('H'), (int)$start->format('i'), 0);
$end = (clone $start)->modify("+{$hours} hours");

try {
    $id = $db->insertChargingPeriod($start->format('Y-m-d H:i:s'), $end->format('Y-m-d H:i:s'), $periodType);

    $managerDir = $_ENV['CAR_CHARGER_MANAGER_DIR'] ?? '';

    $managerResult = [
        'triggered' => false,
        'exit_code' => null
    ];

    if ($managerDir === '') {
        $managerResult['error'] = 'CAR_CHARGER_MANAGER_DIR is not configured';
    } elseif (!function_exists('proc_open')) {
        $managerResult['error'] = 'Process execution is unavailable';
    } else {
        $descriptors = [
            0 => ['pipe', 'r'],
            1 => ['pipe', 'w'],
            2 => ['pipe', 'w']
        ];
        $command = 'cd ' . escapeshellarg($managerDir)
            . ' && venv/bin/python3 car_charger_manager.py 2>&1';
        $process = proc_open(
            $command,
            $descriptors,
            $pipes
        );

        if (is_resource($process)) {
            fclose($pipes[0]);
            $output = stream_get_contents($pipes[1]);
            $errorOutput = stream_get_contents($pipes[2]);
            fclose($pipes[1]);
            fclose($pipes[2]);
            $exitCode = proc_close($process);

            if ($output !== '') {
                error_log("Car charger manager output:\n" . rtrim($output));
            }
            $managerResult['triggered'] = true;
            $managerResult['exit_code'] = $exitCode;
            if ($exitCode !== 0) {
                error_log('Car charger manager failed (exit code ' . $exitCode . '): ' . trim($errorOutput));
                $managerResult['error'] = 'Car charger manager failed; check PHP error log';
            }
        } else {
            $managerResult['error'] = 'Failed to start car charger manager';
        }
    }

    echo json_encode([
        'success' => true,
        'message' => 'Charging period added',
        'data' => [
            'id' => $id,
            'start_time' => $start->format('Y-m-d H:i:s'),
            'end_time' => $end->format('Y-m-d H:i:s'),
            'hours' => $hours,
            'period_type' => $periodType
        ],
        'manager' => $managerResult
    ]);
} catch (Exception $e) {
    http_response_code(500);
    echo json_encode(['error' => 'Failed to add charging period']);
}
?>
