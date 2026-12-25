# Round 3 experiments

Extend the existing trusted local schema 2 experiment contract. Keep application semantics in examples. Preserve the current CLI and small-subject design. Focus on cooperative event scheduling, deterministic time, and preparing small, independent subjects from pinned Git history.

For each real case keep the original source under test intact, isolate the environmental boundary, and derive the expected result independently. Observe actual events from the real implementation. Include a normal control and a probe that appears correct despite missing a required event. A driver reports events and observations only. Avoid release labels, version branches and sleeps as evidence of ordering. Bound every wait and clean up. Keep examples self-contained except for separately supplied upstream sources.

Use only public projects selected by the owner. Operators prepare immutable source exports outside the repository. Do not vendor third-party sources, fixtures, executable artifacts or metadata about the local host, paths, users, other workspaces or sessions. Use only locally available public toolchains and libraries. No networking or dependency installation in experiments. Use original synthetic inputs. No commits, staging, publishing, external writes or host configuration changes.

Keep separate records of observed wall time, simulated elapsed time, and upstream user reports. Never turn a time limit, an observed calendar difference or a hypothetical duration into a measured speedup. Compare to fast existing upstream tests where possible. Keep source preparation and compilation cost visible. Check an equivalent small wall-clock case when this gives independent evidence.
