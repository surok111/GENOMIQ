# J — Open questions and design decisions

All decisions below require review. The proposed defaults do not change current application behavior.

| Decision | Options and consequence | Proposed disposition |
| --- | --- | --- |
| J1 Source evidence | ARTICLE and IDEAS were read via Notion MCP. Linear issues and comments could not be retrieved because the Linear integration is not connected. | Verify TIM-58, TIM-53 and linked decisions against Linear before treating this proposal as approved. |
| J2 Ambiguous bases | Allow literal N with limited identity, or block canonical success where N affects the edit or necessary context. | Prefer unresolved with an explicit reason. Decide exact scope and status mapping. Never treat N as a wildcard. |
| J3 Canonical convention | Leftmost minimal edit, fully justified interval, or both with distinct profiles. They can differ in repeats. | Use versioned leftmost interbase edits for the bounded MVP. Evaluate fully justified views for SPDI/VRS exchange separately. |
| J4 Reference identity | Build plus contig is simple but can conflate resource revisions. Sequence digest is stable only under a defined encoding. | Use immutable sequence identity in the semantic key and keep assembly/manifest provenance. Approve accession and digest policy. |
| J5 UUID ownership | Caller-supplied UUID requires coordination. Service resolution simplifies retries but requires atomic conflict handling. | Prefer service resolution of the canonical key. Keep request and source identities separate. |
| J6 Complex edits | Automatic MNP atomization simplifies output but can lose joint meaning. | Preserve compound source; require explicit, phase-aware policy before any future decomposition. |
| J7 Other ALT in GT | Map to reference, missing or a separate other-allele state. Reference changes the assertion. | Preserve original indices internally. Permit missing only in labeled lossy exports. |
| J8 Number=G | Subset, condition or marginalize likelihoods under an explicit model. These operations differ. | Preserve original vectors by default. Require a separately validated model for derived values. |
| J9 Cross-context proof | Coordinate mapping alone is weak. Alignment plus sequence validation can still be ambiguous. | Require versioned correspondence and local edit comparison. Return unresolved for gaps or multiple mappings. |
| J10 Limits and scope | The existing 50 bp pure-indel limit is a product boundary. Larger or complex edits need separate contracts. | Retain the current limit pending evidence. No SV, CNV, repeat expansion or clinical interpretation engine. |
| J11 Provenance retention | Raw bytes or immutable retrievable source references have different retention obligations. | Require recoverability and digest verification. Decide retention and access policy separately. |
| J12 Reference resources | A manifest can hash supplied bases without proving origin. | Approve source, release, checksum, aliases and trusted acquisition independently. This design selects no specific human reference file. |

## P5-01 owner review

The [forward schema review](P5-01-forward-schema.md) proposes additive
identity and attempt storage. Approval remains outstanding.

| Decision | Owner and consequences |
| --- | --- |
| Write boundary and identity ownership | Database owner to approve service resolution, restricted writer privileges and one-request atomicity. Direct unrestricted inserts cannot prove sequence equivalence. |
| Legacy compatibility (D08) | Ingestion owner to choose a versioned adapter with an explicit batch and recovery contract or a managed cutover after caller inventory. The current legacy writer is incompatible with 0002/0003. |
| Retention and replay (P0-02, D10) | Data governance to decide access, source recoverability, retention and deletion. Expiry can make exact replay impossible. No retention period or compliance claim is assumed. |
| Supersession | Database and ingestion owners to define the namespace and permitted transitions for the P3 supersedes link ID. Reject unsupported targets until approved. |

## Acceptance boundary

The model is ready for design review with the Linear evidence gap explicitly recorded. Approval requires reconciliation with Linear and owner decisions on the canonical profile, reference identity, ambiguity and decomposition policies. Implementation readiness additionally requires conformance results and resolution of the previously verified TIM-58 gaps. Neither the design nor public documentation constitutes clinical validation.
