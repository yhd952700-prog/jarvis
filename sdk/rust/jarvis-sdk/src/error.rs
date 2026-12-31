use thiserror::Error;

/// Errors that can occur when using the Jarvis SDK.
#[derive(Debug, Error)]
pub enum JarvisError {
    /// Authentication failed (HTTP 401).
    #[error("Authentication failed: {0}")]
    Authentication(String),

    /// The requested resource was not found (HTTP 404).
    #[error("Not found: {0}")]
    NotFound(String),

    /// Request validation failed (HTTP 400).
    #[error("Validation error: {message}")]
    Validation {
        message: String,
        field_errors: Vec<String>,
    },

    /// Rate limit exceeded (HTTP 429).
    #[error("Rate limit exceeded, retry after {retry_after_seconds}s")]
    RateLimit {
        message: String,
        retry_after_seconds: u32,
    },

    /// Server-side API error (HTTP 5xx).
    #[error("API error ({status}): {message}")]
    API {
        status: u16,
        message: String,
        request_id: Option<String>,
    },

    /// Request timed out.
    #[error("Request timed out")]
    Timeout,

    /// Network or transport error.
    #[error("Network error: {0}")]
    Network(String),

    /// Error parsing the response.
    #[error("Parse error: {0}")]
    Parse(String),

    /// Invalid configuration.
    #[error("Configuration error: {0}")]
    Config(String),

    /// Other unexpected errors.
    #[error("{0}")]
    Other(String),
}

impl From<reqwest::Error> for JarvisError {
    fn from(err: reqwest::Error) -> Self {
        if err.is_timeout() {
            JarvisError::Timeout
        } else if err.is_status() {
            let status = err.status().unwrap();
            JarvisError::API {
                status: status.as_u16(),
                message: err.to_string(),
                request_id: None,
            }
        } else {
            JarvisError::Network(err.to_string())
        }
    }
}

impl From<serde_json::Error> for JarvisError {
    fn from(err: serde_json::Error) -> Self {
        JarvisError::Parse(err.to_string())
    }
}

impl From<url::ParseError> for JarvisError {
    fn from(err: url::ParseError) -> Self {
        JarvisError::Config(format!("Invalid URL: {}", err))
    }
}

impl JarvisError {
    /// Returns true if the error is retryable.
    pub fn is_retryable(&self) -> bool {
        matches!(
            self,
            JarvisError::Timeout
                | JarvisError::Network(_)
                | JarvisError::RateLimit { .. }
                | JarvisError::API { status: 502..=504, .. }
        )
    }

    /// Returns the HTTP status code if available.
    pub fn status_code(&self) -> Option<u16> {
        match self {
            JarvisError::Authentication(_) => Some(401),
            JarvisError::NotFound(_) => Some(404),
            JarvisError::Validation { .. } => Some(400),
            JarvisError::RateLimit { .. } => Some(429),
            JarvisError::API { status, .. } => Some(*status),
            _ => None,
        }
    }
}
