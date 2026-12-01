## Failing before

On protected Core `main` at `63059c085b007dc434e5c91f208e9391820c009d`, both mapped tests failed locally. The catalog and installer resolved Code Review `0.51.4`. Both tests expected the successor version `0.51.5`.

The dispatcher accepted the exact test mapping under the operator’s delegation to carry out the cutover. The acceptance covers this evidence stage.

The [protected RED run](https://github.com/nold-ai/specfact-cli/actions/runs/46723081748) retained both intended assertion failures with zero errors and zero skips. The evidence reports `failing-first-proven` for signed tests-only commit `ad46d7e6ff52b7514ac2745075a725a05c5351d9`. The downloaded artifact `15527257216` matches GitHub's SHA-256 `ebcfdbdc792194719393eea690deb0cad9b5e20d2a3df639e3fbf9dfa07add69`.

## Passing after

GitHub verified the signature on Modules commit `35a6bbc1b20998373060f2ee34b885da57f117e7`.
The [pinned archive](https://raw.githubusercontent.com/nold-ai/specfact-cli-modules/35a6bbc1b20998373060f2ee34b885da57f117e7/registry/candidates/v2-cutover/specfact-code-review-0.51.5.tar.gz)
matched archive SHA-256 `cffd6c0de604b0e2f4d9695fef38b403cb96eaf0612fd1726fa57e9c529fd09c`
and installed-tree SHA-256 `74071d3c82c92277fecfe6dd6e871fc13e987ee1e8f8f6963e4710a76da8ec38`.
The replacement key verified the signed payload. The retired key was explicitly rejected for that same payload.

The 45 scoped registry, eligibility, runtime-smoke, and release-policy tests passed. The installed Core
`0.55.20` → `0.56.2` → `0.55.20` rehearsal passed for Code Review, Project, and Codebase. All three
original trees were restored. Altered candidate archives left the prior installations intact, and altered
installed trees were rejected. A separate Code Review `0.51.4` → `0.51.5` → `0.51.4` rehearsal
restored the exact predecessor tree using the candidate Core wheel. The installer used a local mirror of
the authenticated archives and skipped module dependency installation. The tested wheel SHA-256 was
`5d03a3ac8546c04186f41501258995057aef1fa138c630ec8717e8418bcf47e7`.

The protected Requirements reconciliation runs on the signed implementation commit.
