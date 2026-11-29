<?php
// API endpoint to proxy camera streams
// GET /camera - main camera stream from port 8000
// GET /camera/airtarget - targeting system stream from port 8100

// Load configuration first
require_once __DIR__ . '/../config/config.php';

// Parse request path
$requestPath = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$basePath = '/camera';

// Extract the endpoint
if (strpos($requestPath, $basePath . '/airtarget') === 0) {
    $endpoint = 'airtarget';
} elseif (strpos($requestPath, $basePath) === 0) {
    $endpoint = 'camera';
} else {
    http_response_code(404);
    header('Content-Type: application/json');
    echo json_encode(['error' => 'Not found']);
    exit;
}

// Forward the request to the appropriate backend service
try {
    if ($endpoint === 'camera') {
        forwardStreamRequest($config->getStreamUrl());
    } elseif ($endpoint === 'airtarget') {
        forwardStreamRequest($config->getTargetingUrl());
    }
} catch (Exception $e) {
    http_response_code(503);
    header('Content-Type: application/json');
    echo json_encode([
        'error' => 'Service unavailable',
        'details' => $config->isDebug() ? $e->getMessage() : null
    ]);
    exit;
}

/**
 * Forward HTTP request to backend service, preserving streaming content
 */
function forwardStreamRequest($backendUrl) {
    global $config;
    
    $method = $_SERVER['REQUEST_METHOD'];
    
    // Extract the path (remove /camera or /camera/airtarget prefix)
    $requestPath = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
    $basePath = '/camera';
    
    // Remove the base path to get the backend path
    if (strpos($requestPath, $basePath . '/airtarget') === 0) {
        $backendPath = substr($requestPath, strlen($basePath . '/airtarget'));
        if (empty($backendPath)) {
            $backendPath = '/';
        }
    } else {
        $backendPath = substr($requestPath, strlen($basePath));
        if (empty($backendPath)) {
            $backendPath = '/';
        }
    }
    
    $query = $_SERVER['QUERY_STRING'] ? '?' . $_SERVER['QUERY_STRING'] : '';
    $url = $backendUrl . $backendPath . $query;

    // Build HTTP context options
    $contextOptions = [
        'http' => [
            'method' => $method,
            'timeout' => 300,
            'ignore_errors' => true,
            'follow_location' => 1,
            'max_redirects' => 5,
            'header' => [
                'User-Agent: PHP Camera Stream Proxy/1.0'
            ]
        ]
    ];

    // Handle request body for POST/PUT
    if (in_array($method, ['POST', 'PUT'])) {
        $body = file_get_contents('php://input');
        $contextOptions['http']['content'] = $body;
        $contextOptions['http']['header'][] = 'Content-Type: ' . ($_SERVER['CONTENT_TYPE'] ?? 'application/json');
        $contextOptions['http']['header'][] = 'Content-Length: ' . strlen($body);
    }

    $context = stream_context_create($contextOptions);

    // Open stream connection
    $handle = @fopen($url, 'r', false, $context);
    
    if ($handle === false) {
        throw new Exception("Failed to connect to backend service at {$url}");
    }

    // Get response headers from stream metadata
    $metadata = stream_get_meta_data($handle);
    if (isset($metadata['wrapper_data'])) {
        // Parse and forward response headers
        foreach ($metadata['wrapper_data'] as $header) {
            if (strpos($header, 'HTTP') === 0) {
                // HTTP status line
                preg_match('/HTTP\/\d\.\d (\d+)/', $header, $matches);
                if (!empty($matches[1])) {
                    http_response_code((int)$matches[1]);
                }
            } else {
                // Skip content-encoding/transfer-encoding headers for direct streaming
                if (!preg_match('/^(Content-Encoding|Transfer-Encoding):/i', $header)) {
                    header($header);
                }
            }
        }
    }

    // Stream response body in chunks (better for large/continuous streams)
    while (!feof($handle)) {
        $chunk = fread($handle, 8192);
        if ($chunk === false) break;
        echo $chunk;
        ob_flush();
        flush();
    }

    fclose($handle);
}
?>
