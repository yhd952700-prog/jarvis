<?php

namespace Jarvis\SDK\Exceptions;

/**
 * Thrown when a requested resource is not found (HTTP 404).
 */
class NotFoundException extends JarvisException
{
    public function __construct($message = '', $requestId = null, $previous = null)
    {
        parent::__construct($message, 404, $requestId, $previous);
    }
}
