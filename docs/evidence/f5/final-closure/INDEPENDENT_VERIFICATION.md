# Independent evidence verification

Source: `f7c04ad9c6a96446a27295b27ad8c8fd945191a8`. Native run: [48182200528](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48182200528).

All four archives were downloaded outside CI and SHA-256 checked against the GitHub artifact digests. Every declared member hash, wheel RECORD entry, sdist/wheel package byte correspondence, JUnit record (167 cases including 18 closure cases per cell), 35 Python module parses, three bundled UI assets and eight screenshot PNGs per cell were verified. The editor and scientific result screenshots were visually inspected in the scoped archive. All ten modified source/test files in each native sdist match the exact source Git blobs (Windows requires checkout CRLF-to-LF normalization; Ubuntu is byte-exact). Archive and package digests and expiry timestamps are preserved in ARTIFACTS.json; original native manifests are in the cell directories.

The scoped repair archive (run 48181495172, artifact 16227811961) was independently verified as well: SHA-256 35d85c9963826094db753b3187e5baa2d4a40179d72548662ea0b72306c3c06b, 167 passed. The initial 166/167 run remains recorded in FAILURE_HISTORY.md. Final qualification follows the repair with no executable changes between scoped and native qualification.

Limits: independent artifact checks are not another native execution or cryptographic publisher authentication. Permission denial is injected at the real mkdir boundary, not a full OS ACL certification. Offline guard covers Python socket/DNS and browser page requests, not an OS air gap. Artifact retention is controlled by GitHub; hashes and manifests are durable repository records.
