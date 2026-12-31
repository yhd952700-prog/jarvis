package com.jarvis.sdk.exceptions;

/**
 * Thrown when a request times out.
 */
public class TimeoutException extends JarvisException {

    public TimeoutException(String message) {
        super(message);
    }

    public TimeoutException(String message, Throwable cause) {
        super(message, cause);
    }
}
