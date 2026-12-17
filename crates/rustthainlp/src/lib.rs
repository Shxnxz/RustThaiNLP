//! Rust ports of PyThaiNLP hot loops.
//!
//! Every port must give output identical to PyThaiNLP 5.4.1 on the
//! wisesight-sentiment golden files (see `harness/` and `tests/`).
//! Ports land here one function at a time; until then the module only
//! exposes its version, and the harness skips functions with no port.

use pyo3::prelude::*;

#[pymodule]
fn _rustthainlp(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
