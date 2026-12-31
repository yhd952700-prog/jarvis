<?php

namespace Jarvis\SDK\Exceptions;

/**
 * Thrown when a request times out.
 */
class TimeoutException extends JarvisException
{
    public function __construct($message = '', $previous = null)
    {
        parent::__construct($message, null, null, $previous);
    }
}
