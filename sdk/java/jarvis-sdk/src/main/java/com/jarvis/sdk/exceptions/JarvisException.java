package com.jarvis.sdk.exceptions;

/**
 * Base exception for all Jarvis SDK errors.
 */
public class JarvisException extends RuntimeException {

    private final int statusCode;
    private final String requestId;

    public JarvisException(String message) {
        super(message);
        this.statusCode = 0;
        this.requestId = null;
    }

    public JarvisException(String message, Throwable cause) {
        super(message, cause);
        this.statusCode = 0;
        this.requestId = null;
    }

    public JarvisException(String message, int statusCode, String requestId) {
        super(message);
        this.statusCode = statusCode;
        this.requestId = requestId;
    }

    public JarvisException(String message, int statusCode, String requestId, Throwable cause) {
        super(message, cause);
        this.statusCode = statusCode;
        this.requestId = requestId;
    }

    public int getStatusCode() {
        return statusCode;
    }

    public String getRequestId() {
        return requestId;
    }
}
