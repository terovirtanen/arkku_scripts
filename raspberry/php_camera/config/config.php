<?php
// Camera stream proxy configuration

class StreamConfig {
    private $streamPort;
    private $targetingPort;
    private $localhost;
    private $streamFormat;
    private $debug;

    public function __construct() {
        $this->streamPort = $this->env('STREAM_PORT', '8000');
        $this->targetingPort = $this->env('TARGETING_PORT', '8100');
        $this->localhost = $this->env('LOCALHOST', '127.0.0.1');
        $this->streamFormat = $this->env('STREAM_FORMAT', 'mjpeg');
        $this->debug = $this->env('DEBUG', 'false') === 'true';
    }

    private function env($key, $default) {
        $val = $_ENV[$key] ?? $_SERVER[$key] ?? getenv($key);
        return ($val !== false && $val !== null && $val !== '') ? $val : $default;
    }

    public function getStreamUrl() {
        return "http://{$this->localhost}:{$this->streamPort}";
    }

    public function getTargetingUrl() {
        return "http://{$this->localhost}:{$this->targetingPort}";
    }

    public function getStreamPort() {
        return $this->streamPort;
    }

    public function getTargetingPort() {
        return $this->targetingPort;
    }

    public function getStreamFormat() {
        return $this->streamFormat;
    }

    public function isDebug() {
        return $this->debug;
    }
}

$config = new StreamConfig();
?>
