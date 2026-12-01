# Public repository readiness review

The tracked Retail sample is fictional and unaffiliated with IKEA. The review searched locally available reachable Git history for conventional GitHub tokens, AWS access keys, OpenAI key prefixes, private key markers and credential-bearing URLs. It also checked tracked paths for environment files, private-key formats, local databases, work and output directories. This is a scoped signature review and cannot prove the absence of all secrets.

An existing commit records one distinct author address outside the GitHub noreply domain. Review whether that address may be public. The Windows path signature located a simulated input name in a privacy regression test. Repository visibility and history were left unchanged.

The app does not require credentials, so no environment template is needed. Ignore local secrets, environment files, virtual environments, run outputs and work directories. Raw uploads are processed in temporary directories, and user data and mapping confirmations remain in the session unless explicitly exported. Detailed reports, quarantine and record exports can include source values. Mapping profiles can disclose headers and worksheet names. Review exports before sharing.

There is no code license currently tracked. Public visibility permits browsing but does not itself grant reuse rights. Select an appropriate license after verifying ownership and rights for all included material. Repeat the security and licensing review before public publication.

## Final audit follow-up

Reachable author and committer fields include non-GitHub-noreply addresses. This report omits their values. In GitHub Settings → Emails, copy the GitHub-provided noreply address, then run `git config --local user.email "YOUR_GITHUB_NOREPLY_ADDRESS"` from this clone. This applies to future commits in this repository. Historical author and committer values remain in existing commits.

Recommend MIT for project-owned source code and documentation once the owner confirms the rights. MIT permits reuse, modification, redistribution and commercial use if the copyright and permission notices are retained, and disclaims warranty. Confirm the right to redistribute the synthetic datasets and generator as well as the actual application screenshots. The sample is synthetic, and the screenshots were captured from the project itself. Dependencies retain their separate licenses. Do not imply ownership of third-party marks or assets. No LICENSE file is proposed for inclusion until the owner approves its terms and scope. [MIT text](https://opensource.org/license/mit)

The public demo should be used with synthetic or anonymized test data only. The warning appears on both upload pages. Browser CSV downloads neutralize formula-like cells while preserving signed finite numbers. Metadata exports retain their existing formula protection. CLI artifacts preserve evidence for local analysis and should be treated as data-bearing files. Uploads use temporary directories, checked extensions and size limits. Filenames are not used as upload destination paths. The local demo lacks production authentication.
