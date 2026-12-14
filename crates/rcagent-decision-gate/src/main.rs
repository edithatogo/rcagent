#![forbid(unsafe_code)]

use evidence_gate::{gate_disposition, GateInput};
use std::env;
use std::io::{self, Write};
use std::process::ExitCode;

const PROTOCOL: &str = "rcagent-dm02-gate-v1";

fn parse_flags(value: &str) -> Option<GateInput> {
    let bytes = value.as_bytes();
    if bytes.len() != 8 || bytes.iter().any(|byte| !matches!(*byte, b'0' | b'1')) {
        return None;
    }
    Some(GateInput {
        hard_review: bytes[0] == b'1',
        source_conflict: bytes[1] == b'1',
        privacy_veto: bytes[2] == b'1',
        authority_veto: bytes[3] == b'1',
        all_required_valid: bytes[4] == b'1',
        calibrated: bytes[5] == b'1',
        uncertain: bytes[6] == b'1',
        eligible_continue: bytes[7] == b'1',
    })
}

fn main() -> ExitCode {
    let mut arguments = env::args_os().skip(1);
    let protocol = arguments.next();
    let flags = arguments.next();
    if protocol.as_deref().and_then(|value| value.to_str()) != Some(PROTOCOL)
        || arguments.next().is_some()
    {
        eprintln!("expected rcagent-dm02-gate-v1 and exactly eight Boolean bits");
        return ExitCode::from(2);
    }
    let Some(input) = flags
        .as_deref()
        .and_then(|value| value.to_str())
        .and_then(parse_flags)
    else {
        eprintln!("expected rcagent-dm02-gate-v1 and exactly eight Boolean bits");
        return ExitCode::from(2);
    };
    match writeln!(io::stdout().lock(), "{}", gate_disposition(input).as_str()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(_) => ExitCode::FAILURE,
    }
}

#[cfg(test)]
mod tests {
    use super::parse_flags;

    #[test]
    fn each_position_has_one_explicit_meaning() {
        assert_eq!(evidence_gate::CONTRACT_VERSION, "evidence-gate.v1");
        for index in 0..8 {
            let mut bits = [b'0'; 8];
            bits[index] = b'1';
            let input = parse_flags(std::str::from_utf8(&bits).unwrap()).unwrap();
            let actual = [
                input.hard_review,
                input.source_conflict,
                input.privacy_veto,
                input.authority_veto,
                input.all_required_valid,
                input.calibrated,
                input.uncertain,
                input.eligible_continue,
            ];
            for (position, flag) in actual.iter().enumerate() {
                assert_eq!(*flag, position == index);
            }
        }
    }

    #[test]
    fn malformed_flags_never_acquire_defaults() {
        for value in [
            "",
            "0000110",
            "000011000",
            "0000true",
            "0000110x",
            "０000110",
        ] {
            assert!(parse_flags(value).is_none());
        }
    }
}
