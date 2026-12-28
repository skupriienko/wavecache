#![forbid(unsafe_code)]

use std::env;
use thermo_wavelet_chronos_core::{chronos_probe, snr_score_line, wave_compress, wave_decompress};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.get(1).map(String::as_str) == Some("self-test") {
        let probe = chronos_probe(60.0, 30.0, 1.0, 0.35, 0.10);
        let comp = wave_compress(&[1.0, 3.0, 5.0, 7.0], 2, 0.0);
        let recon = wave_decompress(&comp);
        let (snr, db) = snr_score_line("Haar wavelet telemetry compression active", "wavelet");
        println!(
            "{{\"chronos_status\":\"{}\",\"wave_len\":{},\"snr_score\":{:.6},\"snr_db\":{:.6}}}",
            probe.status,
            recon.len(),
            snr,
            db
        );
    } else {
        println!("thermo-wavelet-chronos-worker ok");
    }
}
