# reinvent-2026-continuum-supply-chain

**Status: work in progress.** Nothing here has been run yet. Code and results will be added as each step is tested in a sandbox account.

Part of a series on re:Invent 2026 launches. The first one, a governed fraud-investigation agent built on Athena DuckDB, IAM agent identity, Aurora branching, and AWS Greenlight, is in [reinvent-2026-governed-fraud-agent](https://github.com/anngyn/reinvent-2026-governed-fraud-agent).

## Launch

AWS Continuum: software supply chain (Preview) and threat modeling (GA)

## Problem

Coding agents install packages and MCP servers on their own, and nobody reviews every one. Continuum's supply chain capability checks open-source packages and MCP servers before installation and blocks the ones identified as malicious. Its threat modeling analyzes designs or source code using STRIDE.

## Plan

1. Put the supply chain check in front of a coding agent and a build pipeline, and record what it allows and blocks.
2. Run threat modeling on the governed fraud agent from the earlier workshop and compare its findings with the controls that workshop added.
3. Note which Continuum capabilities are gated preview and could not be tried.

## Notes

- Region, cost, and anything that did not work as documented will be recorded here once it has been run.
- Account IDs and other identifiers are replaced with placeholders before anything is committed.
