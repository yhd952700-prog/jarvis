//! Official Jarvis AI OS SDK for Rust.
//!
//! This crate provides a fully async Rust client for the Jarvis AI OS API,
//! supporting agents, memory, knowledge bases, tasks, and health checks.
//!
//! # Quick Start
//!
//! ```no_run
//! use jarvis_sdk::JarvisClient;
//!
//! # #[tokio::main]
//! # async fn main() -> Result<(), Box<dyn std::error::Error>> {
//! let client = JarvisClient::builder()
//!     .api_key("your-api-key")
//!     .build()?;
//!
//! let agents = client.agents().list().await?;
//! println!("Found {} agents", agents.len());
//! # Ok(())
//! # }
//! ```

pub mod agents;
pub mod client;
pub mod error;
pub mod knowledge;
pub mod memory;
pub mod types;

pub use client::{JarvisClient, JarvisConfig};
pub use error::JarvisError;
pub use types::*;
