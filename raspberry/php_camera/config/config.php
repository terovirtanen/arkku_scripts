<?php
// Camera stream proxy configuration

class StreamConfig {
    private $streamPort;
    private $targetingPort;
    private $localhost;
    private $streamFormat;
    private $debug;

    public function __construct() {
        $this->streamPort = getenv('STREAM_PORT') ?: '8000';
        $this->targetingPort = getenv('TARGETING_PORT') ?: '8100';
        $this->localhost = getenv('LOCALHOST') ?: '127.0.0.1';
        $this->streamFormat = getenv('STREAM_FORMAT') ?: 'mjpeg';
        $this->debug = getenv('DEBUG') === 'true';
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
