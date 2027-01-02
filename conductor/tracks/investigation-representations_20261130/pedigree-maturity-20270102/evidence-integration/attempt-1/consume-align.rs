//! Offline, proposal-only consumer of pinned Align APIs. No reviewer is registered.
use align::contracts::{AlignmentDocument, Relation, SourceRights};
use align::evidence::{DecisionHistory, EvidenceContext, ReviewedSelection, SourceMaterial, TrustedReviewers, assess};
use align::graph::{coverage, structural_diagnostics};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, path::Path};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let arguments: Vec<String> = std::env::args().collect();
    if arguments.len() != 3 { return Err("usage: consume-align document.json source-material.json".into()); }
    let document_text = fs::read_to_string(&arguments[1])?;
    let document = AlignmentDocument::from_json(&document_text)?;
    document.validate()?;
    let materials: Value = serde_json::from_str(&fs::read_to_string(&arguments[2])?)?;
    let directory = Path::new(&arguments[2]).parent().ok_or("source material directory missing")?;
    let mut observed = BTreeMap::new();
    for item in materials.as_array().ok_or("source inventory must be an array")? {
        // These are project-owned public sources copied and checked by the host
        // adapter. This manifest is not imported as reviewer or clinical authority.
        if item["rights"] != "public_cleared" { return Err("source rights not admitted by this consumer".into()); }
        let id = item["id"].as_str().ok_or("source id missing")?.to_owned();
        let revision = item["revision"].as_str().ok_or("source revision missing")?.to_owned();
        let path = item["path"].as_str().ok_or("source path missing")?;
        if Path::new(path).is_absolute() || path.split('/').any(|part| part == "..") { return Err("source path outside bundle".into()); }
        let text = fs::read_to_string(directory.join(path))?;
        if observed.insert(id, (text, revision)).is_some() { return Err("duplicate observed source".into()); }
    }
    let context = EvidenceContext {
        sources: observed.iter().map(|(id, (text, revision))| (id.clone(), SourceMaterial { text, revision, rights: SourceRights::PublicCleared })).collect(),
        ..EvidenceContext::default()
    };
    let mut proposals = Vec::new();
    let mut assessments = Vec::new();
    for assertion in &document.assertions {
        proposals.push(DecisionHistory::propose(&document, &assertion.id)?);
        assessments.push(json!({"id": assertion.id, "assessment": assess(&document, &assertion.id, &context)?}));
    }
    // An empty registry and proposed histories cannot become reviewed evidence.
    let selected = ReviewedSelection::from_histories(&document, &context, &TrustedReviewers::new(), &proposals)?;
    if !selected.checked_ids_for(&document)?.is_empty() { return Err("unreviewed proposal acquired authority".into()); }

    // Discriminating controls exercise the actual library, not a replica of it.
    let assertion = document.assertions.first().ok_or("no proposal to assess")?;
    let mut altered = observed.clone();
    altered.values_mut().next().ok_or("no source")?.0.push(' ');
    let altered_context = EvidenceContext {
        sources: altered.iter().map(|(id, (text, revision))| (id.clone(), SourceMaterial { text, revision, rights: SourceRights::PublicCleared })).collect(),
        ..EvidenceContext::default()
    };
    let changed_bytes = assess(&document, &assertion.id, &altered_context)?;
    if changed_bytes.disposition == "candidate_for_review" { return Err("changed source bytes accepted".into()); }
    let unknown_context = EvidenceContext {
        sources: observed.iter().map(|(id, (text, revision))| (id.clone(), SourceMaterial { text, revision, rights: SourceRights::Unknown })).collect(),
        ..EvidenceContext::default()
    };
    let unknown_rights = assess(&document, &assertion.id, &unknown_context)?;
    if unknown_rights.disposition == "candidate_for_review" { return Err("unknown source rights accepted".into()); }
    let duplicate = document_text.replacen('{', "{\"schema_version\":1,", 1);
    let duplicate_error = AlignmentDocument::from_json(&duplicate).err().ok_or("duplicate JSON key accepted")?;
    println!("{}", serde_json::to_string_pretty(&json!({
        "schema_version": 1,
        "document_sha256": document.digest()?,
        "structural_valid": true,
        "proposal_only": true,
        "trusted_reviewers_registered": 0,
        "reviewed_ids": selected.checked_ids_for(&document)?,
        "proposals": proposals,
        "assessments": assessments,
        "verification_record_coverage": coverage(&document, &selected, "project-contract-v1", "verification-records-v1")?,
        "structural_graph": structural_diagnostics(&document, &[Relation::Partial, Relation::Related])?,
        "controls": {"changed_source_bytes": changed_bytes, "unknown_source_rights": unknown_rights, "duplicate_key_error": duplicate_error.code()},
        "scientific_approval": false,
        "clinical_approval": false,
        "scope": "Source integrity and proposal bookkeeping; graph coverage does not establish scientific or clinical validity."
    }))?);
    Ok(())
}
