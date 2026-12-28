#![forbid(unsafe_code)]

use std::collections::{HashMap, HashSet};
use std::f64::consts::FRAC_1_SQRT_2;

#[derive(Debug, Clone, PartialEq)]
pub struct CacheEntry {
    pub key: String,
    pub size_bytes: usize,
    pub cost: f64,
    pub access_count: u64,
    pub age_seconds: f64,
    pub entropy: f64,
    pub priority: f64,
}

#[derive(Debug, Clone, PartialEq)]
pub struct ThermoEvictionResult {
    pub kept_keys: Vec<String>,
    pub evicted_keys: Vec<String>,
    pub kept_bytes: usize,
    pub evicted_bytes: usize,
    pub free_energies: Vec<(String, f64)>,
    pub probabilities: Vec<(String, f64)>,
}

pub fn thermo_evict(
    entries: &[CacheEntry],
    capacity_bytes: usize,
    temperature: f64,
    decay_rate: f64,
) -> ThermoEvictionResult {
    if entries.is_empty() {
        return ThermoEvictionResult {
            kept_keys: Vec::new(),
            evicted_keys: Vec::new(),
            kept_bytes: 0,
            evicted_bytes: 0,
            free_energies: Vec::new(),
            probabilities: Vec::new(),
        };
    }

    let temp = temperature.max(1e-6);
    let decay = decay_rate.max(0.0);

    let mut free_energies: Vec<(String, f64)> = Vec::with_capacity(entries.len());
    let mut log_weights: Vec<f64> = Vec::with_capacity(entries.len());

    for entry in entries {
        let utility = (1.0 + entry.access_count as f64).ln()
            - decay * entry.age_seconds.max(0.0)
            + entry.priority;
        let free_energy = entry.cost - temp * (utility + entry.entropy);
        free_energies.push((entry.key.clone(), free_energy));
        log_weights.push(-free_energy / temp);
    }

    let max_lw = log_weights
        .iter()
        .copied()
        .fold(f64::NEG_INFINITY, f64::max);
    let exp_weights: Vec<f64> = log_weights.iter().map(|lw| (lw - max_lw).exp()).collect();
    let sum_exp: f64 = exp_weights.iter().sum::<f64>().max(1e-18);

    let probabilities: Vec<(String, f64)> = entries
        .iter()
        .zip(exp_weights.iter())
        .map(|(e, w)| (e.key.clone(), w / sum_exp))
        .collect();

    let mut ranked: Vec<(usize, f64, &str)> = entries
        .iter()
        .enumerate()
        .map(|(idx, e)| (idx, probabilities[idx].1, e.key.as_str()))
        .collect();

    ranked.sort_by(|a, b| {
        a.1.partial_cmp(&b.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| a.2.cmp(b.2))
    });

    let mut total_bytes: usize = entries.iter().map(|e| e.size_bytes).sum();
    let mut evicted_set: HashSet<usize> = HashSet::new();
    let mut evicted_keys: Vec<String> = Vec::new();
    let mut evicted_bytes: usize = 0;

    for (idx, _prob, _key) in &ranked {
        if total_bytes <= capacity_bytes {
            break;
        }
        let sz = entries[*idx].size_bytes;
        total_bytes = total_bytes.saturating_sub(sz);
        evicted_bytes += sz;
        evicted_set.insert(*idx);
        evicted_keys.push(entries[*idx].key.clone());
    }

    let mut kept_keys: Vec<String> = Vec::new();
    let mut kept_bytes: usize = 0;
    for (idx, entry) in entries.iter().enumerate() {
        if !evicted_set.contains(&idx) {
            kept_keys.push(entry.key.clone());
            kept_bytes += entry.size_bytes;
        }
    }

    ThermoEvictionResult {
        kept_keys,
        evicted_keys,
        kept_bytes,
        evicted_bytes,
        free_energies,
        probabilities,
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct ChronosProbeResult {
    pub status: String,
    pub survival_probability: f64,
    pub hazard_rate: f64,
    pub remaining_ttl_seconds: f64,
}

pub fn chronos_probe(
    ttl_seconds: f64,
    age_seconds: f64,
    shape: f64,
    refresh_threshold: f64,
    expire_threshold: f64,
) -> ChronosProbeResult {
    let ttl = ttl_seconds.max(1e-6);
    let age = age_seconds.max(0.0);
    let k = shape.max(1e-6);
    let lambda = 1.0 / ttl;
    let u = lambda * age;

    let survival = (-u.powf(k)).exp();
    let hazard = if age == 0.0 && k < 1.0 {
        f64::INFINITY
    } else if (k - 1.0).abs() < 1e-12 {
        lambda
    } else {
        lambda * k * u.powf(k - 1.0)
    };

    let status = if age >= ttl || survival < expire_threshold {
        "expired".to_string()
    } else if survival < refresh_threshold {
        "refresh".to_string()
    } else {
        "fresh".to_string()
    };

    ChronosProbeResult {
        status,
        survival_probability: survival,
        hazard_rate: hazard,
        remaining_ttl_seconds: (ttl - age).max(0.0),
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct WaveletCompressed {
    pub original_len: usize,
    pub padded_len: usize,
    pub levels: usize,
    pub approx: Vec<f64>,
    pub nonzero_details: Vec<(usize, f64)>,
    pub compression_ratio: f64,
    pub energy_ratio: f64,
}

pub fn wave_compress(signal: &[f64], levels: usize, threshold: f64) -> WaveletCompressed {
    if signal.is_empty() {
        return WaveletCompressed {
            original_len: 0,
            padded_len: 0,
            levels: 0,
            approx: Vec::new(),
            nonzero_details: Vec::new(),
            compression_ratio: 1.0,
            energy_ratio: 1.0,
        };
    }

    let orig_len = signal.len();
    let padded_len = orig_len.next_power_of_two().max(2);
    let max_levels = padded_len.trailing_zeros() as usize;
    let eff_levels = levels.clamp(1, max_levels);

    let mut buf = Vec::with_capacity(padded_len);
    buf.extend_from_slice(signal);
    let last_val = *signal.last().unwrap_or(&0.0);
    buf.resize(padded_len, last_val);

    let energy_original: f64 = buf.iter().map(|x| x * x).sum();

    let mut level_details: Vec<Vec<f64>> = Vec::with_capacity(eff_levels);
    let mut cur_len = padded_len;

    for _ in 0..eff_levels {
        let half = cur_len / 2;
        let mut approx = Vec::with_capacity(half);
        let mut detail = Vec::with_capacity(half);
        for i in 0..half {
            let a = buf[2 * i];
            let b = buf[2 * i + 1];
            approx.push((a + b) * FRAC_1_SQRT_2);
            detail.push((a - b) * FRAC_1_SQRT_2);
        }
        buf[..half].copy_from_slice(&approx);
        level_details.push(detail);
        cur_len = half;
    }

    let approx_final = buf[..cur_len].to_vec();
    let mut flat_details: Vec<f64> = Vec::with_capacity(padded_len - cur_len);
    for detail in level_details.iter().rev() {
        flat_details.extend_from_slice(detail);
    }

    let thr = threshold.max(0.0);
    let mut nonzero_details: Vec<(usize, f64)> = Vec::new();
    for (idx, &val) in flat_details.iter().enumerate() {
        if val.abs() >= thr && val != 0.0 {
            nonzero_details.push((idx, val));
        }
    }

    let retained_coeffs = approx_final.len() + nonzero_details.len();
    let compression_ratio = padded_len as f64 / retained_coeffs.max(1) as f64;
    let energy_retained: f64 = approx_final.iter().map(|x| x * x).sum::<f64>()
        + nonzero_details.iter().map(|(_, d)| d * d).sum::<f64>();
    let energy_ratio = if energy_original > 0.0 {
        energy_retained / energy_original
    } else {
        1.0
    };

    WaveletCompressed {
        original_len: orig_len,
        padded_len,
        levels: eff_levels,
        approx: approx_final,
        nonzero_details,
        compression_ratio,
        energy_ratio,
    }
}

pub fn wave_decompress(comp: &WaveletCompressed) -> Vec<f64> {
    if comp.original_len == 0 || comp.padded_len == 0 {
        return Vec::new();
    }

    let approx_len = comp.approx.len();
    let detail_len = comp.padded_len.saturating_sub(approx_len);
    let mut flat_details = vec![0.0_f64; detail_len];
    for &(idx, val) in &comp.nonzero_details {
        if idx < detail_len {
            flat_details[idx] = val;
        }
    }

    let mut buf = comp.approx.clone();
    let mut detail_offset = 0usize;
    let mut cur_len = approx_len;

    for _ in 0..comp.levels {
        let next_len = cur_len * 2;
        let detail = &flat_details[detail_offset..detail_offset + cur_len];
        let mut next_buf = Vec::with_capacity(next_len);
        for i in 0..cur_len {
            let a = buf[i];
            let d = detail[i];
            next_buf.push((a + d) * FRAC_1_SQRT_2);
            next_buf.push((a - d) * FRAC_1_SQRT_2);
        }
        buf = next_buf;
        detail_offset += cur_len;
        cur_len = next_len;
    }

    buf.truncate(comp.original_len);
    buf
}

fn tokenize_ascii(text: &str) -> Vec<String> {
    let mut tokens = Vec::new();
    let mut current = String::new();
    for ch in text.chars() {
        if ch.is_ascii_alphanumeric() || ch == '_' {
            current.push(ch.to_ascii_lowercase());
        } else if !current.is_empty() {
            tokens.push(std::mem::take(&mut current));
        }
    }
    if !current.is_empty() {
        tokens.push(current);
    }
    tokens
}

fn is_filler_line(trimmed_lower: &str) -> bool {
    matches!(
        trimmed_lower,
        "ok" | "done"
            | "loading..."
            | "loading"
            | "please wait"
            | "acknowledging"
            | "ready"
            | "hello"
            | "hi"
            | "thanks"
            | "thank you"
    )
}

#[derive(Debug, Clone, PartialEq)]
pub struct SnrLineScore {
    pub line: String,
    pub snr_score: f64,
    pub snr_db: f64,
    pub kept: bool,
}

pub fn snr_score_line(line: &str, query: &str) -> (f64, f64) {
    let trimmed = line.trim();
    let tokens = tokenize_ascii(trimmed);
    if tokens.is_empty() {
        return (0.0, -60.0);
    }

    let non_ws: Vec<char> = trimmed.chars().filter(|c| !c.is_whitespace()).collect();
    if non_ws.is_empty() {
        return (0.0, -60.0);
    }

    let mut counts: HashMap<char, usize> = HashMap::new();
    for &ch in &non_ws {
        *counts.entry(ch).or_insert(0) += 1;
    }
    let total_chars = non_ws.len() as f64;
    let entropy: f64 = counts
        .values()
        .map(|&c| {
            let p = c as f64 / total_chars;
            -p * p.log2()
        })
        .sum();
    let norm_entropy = (entropy / 4.5).min(1.0);

    let unique_tokens: HashSet<&str> = tokens.iter().map(String::as_str).collect();
    let lexical_density = unique_tokens.len() as f64 / tokens.len() as f64;
    let len_factor = if tokens.len() >= 3 {
        1.0
    } else {
        tokens.len() as f64 / 3.0
    };

    let base = 0.45 * norm_entropy + 0.35 * lexical_density + 0.20 * len_factor;

    let query_tokens: HashSet<String> = tokenize_ascii(query).into_iter().collect();
    let combined = if query_tokens.is_empty() {
        base
    } else {
        let overlap_count = query_tokens
            .iter()
            .filter(|qt| unique_tokens.contains(qt.as_str()))
            .count();
        let overlap = overlap_count as f64 / query_tokens.len() as f64;
        0.70 * base + 0.30 * overlap
    };

    let filler_mult = if is_filler_line(&trimmed.to_ascii_lowercase()) {
        0.15
    } else {
        1.0
    };

    let score = (combined * filler_mult).clamp(0.0, 0.9999);
    let snr_db = 10.0 * (score / (1.0 - score).max(1e-6)).log10();
    (score, snr_db)
}

pub fn snr_filter_lines(lines: &[String], query: &str, min_snr: f64) -> Vec<SnrLineScore> {
    lines
        .iter()
        .map(|line| {
            let (snr_score, snr_db) = snr_score_line(line, query);
            SnrLineScore {
                line: line.clone(),
                snr_score,
                snr_db,
                kept: snr_score >= min_snr,
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_thermo_evict_respects_capacity() {
        let entries = vec![
            CacheEntry {
                key: "hot".to_string(),
                size_bytes: 500,
                cost: 0.5,
                access_count: 50,
                age_seconds: 5.0,
                entropy: 0.8,
                priority: 1.0,
            },
            CacheEntry {
                key: "cold".to_string(),
                size_bytes: 600,
                cost: 0.6,
                access_count: 0,
                age_seconds: 500.0,
                entropy: 0.1,
                priority: 0.0,
            },
        ];
        let res = thermo_evict(&entries, 700, 1.0, 0.001);
        assert_eq!(res.kept_keys, vec!["hot"]);
        assert_eq!(res.evicted_keys, vec!["cold"]);
        assert_eq!(res.kept_bytes, 500);
        assert_eq!(res.evicted_bytes, 600);
    }

    #[test]
    fn test_chronos_probe_states() {
        let fresh = chronos_probe(100.0, 10.0, 1.0, 0.35, 0.10);
        assert_eq!(fresh.status, "fresh");
        let refresh = chronos_probe(100.0, 80.0, 1.0, 0.50, 0.10);
        assert_eq!(refresh.status, "refresh");
        let expired = chronos_probe(100.0, 105.0, 1.0, 0.35, 0.10);
        assert_eq!(expired.status, "expired");
    }

    #[test]
    fn test_wave_compress_roundtrip_lossless() {
        let sig = vec![1.0, 2.0, 4.0, 8.0, 3.0, 5.0];
        let comp = wave_compress(&sig, 2, 0.0);
        let recon = wave_decompress(&comp);
        assert_eq!(recon.len(), sig.len());
        for (a, b) in sig.iter().zip(recon.iter()) {
            assert!((a - b).abs() < 1e-9);
        }
    }

    #[test]
    fn test_snr_filter_drops_filler_and_separators() {
        let lines = vec![
            "---".to_string(),
            "loading...".to_string(),
            "Boltzmann cache eviction reduced KV pressure by 42%".to_string(),
        ];
        let res = snr_filter_lines(&lines, "cache eviction", 0.35);
        assert!(!res[0].kept);
        assert!(!res[1].kept);
        assert!(res[2].kept);
    }
}
