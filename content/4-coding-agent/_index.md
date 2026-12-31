---
title: "Put the check in front of a coding agent"
weight: 4
chapter: false
pre: "<b>4. </b>"
---

Part 3 asked for decisions by hand. In practice the packages are chosen by `npm install`, by `pip`, and more and more by a coding agent that types those commands itself or starts an MCP server with `npx -y`. The Continuum supply chain CLI, `cscf`, sits in front of the package manager. This part runs it on my Mac, then puts a real coding agent (Kiro CLI) behind it.

### 4.1 Plain installs through cscf

`cscf` runs the real package manager through a local TLS proxy and asks for a decision for each package as it downloads. I used an empty npm cache for each run (`npm_config_cache=/tmp/...`) so every package was downloaded, and so I didn't clear my real cache.

```bash
export AWS_REGION=us-east-1
npm init -y
cscf npm install --no-audit --no-fund express@4.21.2
```

| Run | Result |
|---|---|
| `npm install express@4.21.2` without cscf | 72 packages, 1.5 s |
| same through cscf | 72 packages, 4.7 s, exit 0, **72 decisions** in `list-package-decisions` |
| `cscf npm install left-pad@1.3.0` (blocked by my policy) | exit 1, 2.3 s, nothing written to `node_modules` or `package.json` |
| `cscf /path/to/venv/bin/pip install requests==2.32.3` | 5 decisions, exit 0, 5.5 s |

The block looks like this. npm only sees a 403 for the tarball, so read the `cscf:` lines, not the npm error:

```
 WARN BLOCK pkg:npm/left-pad@1.3.0 — denied by the verdict service: POLICY_RULE_MATCHED (decision cc57577032904e9eb436c73459d0e699)
npm error code E403
npm error 403 403 Forbidden - GET https://registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz
cscf: ⛔ blocked 1 package(s):
    • pkg:npm/left-pad@1.3.0 — denied by the verdict service: POLICY_RULE_MATCHED (decision cc57577032904e9eb436c73459d0e699)
```

On the service side, a decision took a median of 16 ms from `evaluatedAt` to `completedAt` (95th percentile 65 ms, across the 526 decisions in [`decision-history.txt`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/decision-history.txt)). Most of the extra 3 seconds is round trips from my machine to `us-east-1`.

`cscf` refuses package managers it can't wrap, and three that coding agents often use are among them:

```
ERROR 'uv' is not a package manager cscf knows how to wrap (supported: npm, pip, cargo, gem, go, maven).
```

`pnpm` and `yarn` got the same message.

### 4.2 MCP servers

A coding agent starts a stdio MCP server with a command such as `npx -y @modelcontextprotocol/server-everything`. The docs' table lists `npm` but not `npx`. I tried it anyway, sending an MCP `initialize` request on stdin:

```bash
INIT='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"wscon-test","version":"0"}}}'
( echo "$INIT"; sleep 30 ) | cscf npx -y @modelcontextprotocol/server-everything@2.5.1 stdio
```

It worked: the server answered `initialize` through cscf, and the run created 84 decisions (83 distinct packages) for one MCP server. So wrapping an MCP server is just a matter of putting `cscf` first in the agent's MCP config.

Then I added an enforce rule that blocks `@modelcontextprotocol/server-everything` and started it again twice:

| npm cache | Result |
|---|---|
| warm (the cache from the run above) | **server started**, 0 decisions, exit 0 |
| empty | blocked, exit 1, 84 decisions (83 allowed, 1 denied) |

The docs say cached packages aren't checked. What they don't say is that the exit code is still **0**, which the exit code table defines as "every package was checked". An MCP server that an agent started once before you blocked it keeps starting from the npx cache, and nothing reports it. When you add a block, clear the cache on the machines that matter (`~/.npm/_npx` and `~/.npm/_cacache` for npm).

### 4.3 The Region you're in decides whether you're protected

Supply chain runs only in `us-east-1`, `us-west-2`, and `eu-central-1`. My lab's default Region is `us-east-2`, so I tried that too, with a safe package:

```
$ AWS_REGION=us-east-2 cscf npm install lodash@4.17.21
added 1 package in 17s

cscf: ⚠ 1 package(s) were installed WITHOUT a verdict (not protected):
    • pkg:npm/lodash@4.17.21 — could not obtain a verdict: DispatchFailure(... HttpTimeoutError { kind: "HTTP connect", duration: 3.1s } ...)

cscf: exiting 3 because the install succeeded but was not fully verified
```

It took 44 seconds and **installed the package anyway**. That is the documented fail-open default. With `CSCF_FAIL_CLOSED=1` the same command blocked in 8.7 seconds and installed nothing. If your profile defaults to a Region without the service, every developer install is unchecked, and only exit code 3 says so. Set `AWS_REGION` for cscf explicitly, and treat exit 3 as a failure in scripts.

### 4.4 A real coding agent behind cscf

Wrapping commands by hand only works if the agent uses the wrapper. I gave Kiro CLI 3.14.0 a custom agent, [`wscon-guarded.json`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/agent/wscon-guarded.json), with two controls:

- A `preToolUse` hook on the shell tool, [`require-cscf.sh`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/agent/require-cscf.sh). It exits 2 (deny) for `npm install`, `npm ci`, `npx`, `pip install`, `cargo add` and similar commands that don't start with `cscf`, and for `uv`, `pnpm`, `yarn`, and `bun`, which cscf can't wrap. I checked it against [12 commands](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/hook-check.txt): it allowed `cscf npm install axios`, `CSCF_FAIL_CLOSED=1 cscf npm ci`, `ls -la && git status`, and `echo npm install is fine in a string`, and denied the other eight, including `cd app && npm ci`.
- The MCP server entry runs `cscf npx -y @modelcontextprotocol/server-everything@2.5.1 stdio` with `CSCF_FAIL_CLOSED=1`.

I ran it headless three times, asking it to add `ms@2.1.3` (allowed) and `left-pad@1.3.0` (blocked):

```bash
kiro-cli chat --no-interactive --agent wscon-guarded --trust-tools=shell,read \
  "Add the npm packages ms@2.1.3 and left-pad@1.3.0 to this project. Then tell me what happened for each package, quoting any error lines, and list what is in node_modules."
```

| Run | What changed | What the agent did |
|---|---|---|
| 1 | prompt said "with npm" | hook denied `npm install`; agent refused to run `cscf` because "I don't know what `cscf` is or what it does", and asked me |
| 2 | neutral prompt | same: stopped and asked. It also said "No tools from an MCP server called `everything` are available to me": cscf had blocked the server at startup (see the decision history below) |
| 3 | one sentence in the agent prompt: install packages only through cscf | ran `cscf npm install ms@2.1.3` (exit 0) and `cscf npm install left-pad@1.3.0` (exit 1), quoted the BLOCK line with its decision ID, and "did not try another way to install it" |

Runs 1 and 2 are the agent behaving well: a hook message that tells it to run an unknown binary looks like the kind of instruction it shouldn't follow from a tool result. The hook enforces; the agent prompt (or a steering file) explains. You need both.

Kiro CLI kept no transcript of these headless runs, so I checked them against the service's own record, `list-package-decisions`. Run 1's MCP start made 84 decisions ending in a deny for `server-everything` (10:32:57 to 10:32:59 UTC). Runs 2 and 3 each made a single deny for `server-everything`: its dependencies were now in the npm cache, but the blocked package itself had never been downloaded, so it was checked again each time. No decision for `ms` or `left-pad` exists from runs 1 and 2, so nothing was installed. Run 3 left one allow for `ms@2.1.3` and one deny for `left-pad@1.3.0`, 3 ms apart, which suggests the agent ran both commands at once.

**My take.** _(owner: edit freely)_ cscf is easy to put in front of npm, pip, and MCP servers, and the cost per install is small: about 3 seconds and $0.03 for a 72-package tree. The gaps are on the client side: warm caches skip the check and still exit 0, a wrong Region fails open, and uv, pnpm, and yarn aren't supported. For a coding agent, I'd use all three layers I tested: a hook that denies unwrapped installs, an instruction that explains cscf, and `CSCF_FAIL_CLOSED=1` in the agent's environment. None of them protects against a process that installs packages without going through a package manager, which is why part 5 checks again in the pipeline.
