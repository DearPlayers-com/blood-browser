# Stage 3 — exit costs, cold code and automated pages

The tier remains opt-in. BLOOD_JS_JIT=baseline enables execution,
0 disables it, and profile adds clocks. The separate packet worker
has its own enabled flag; use baselineAttempts, not that flag.

## Controls

Linux x64, Blood 0.0.21, clang 18; builds via ./install.sh build
with BLOOD_QUERY_V2_COLD=0. Old-browser uses the 4a2ba9d binary:
git diff --stat 4a2ba9d 27a0bf3 shows only tiergap.mjs. The same
binary ran twice as old-browser and old-AA. Permission is a fresh
2e0b8e6 build; step is the 9b65c46 browser; split is the first
stage 3 build at 188c74c. All five controls used BLOOD_JS_JIT=0.
One interleaved invocation, seven rotating repeats pinned to 4-11,
40 rounds. Ratios of median times, geometric means across page
kernels, followed by paired per-repeat ratios:

old-AA/old-browser: 0.967×; paired repeats 0.864, 0.937, 0.831, 1.096, 1.109, 0.942, 0.848 (median 0.937).
permission/old-browser: 0.895×; paired repeats 0.697, 1.011, 1.039, 0.949, 0.968, 0.872, 0.827 (median 0.949).
step/permission: 1.108×; paired repeats 0.989, 1.039, 1.044, 0.989, 1.180, 0.962, 1.331 (median 1.039).
split/step: 0.945×; paired repeats 1.037, 0.957, 0.947, 0.986, 0.881, 0.964, 0.925 (median 0.957).
split/old-browser: 0.936×; paired repeats 0.715, 1.004, 1.027, 0.926, 1.007, 0.809, 1.018 (median 1.004).

The earlier 27% regression did not reproduce consistently. The step
build took 0.991× old in this run. Permission alone showed no reliable
loss. The linked step build still had a runtime mode argument despite
inline(always); plain never pushed spare frames or counted tier edges.
Specializing the shared arms by type produced separate machine entries
and changed the step/permission gap, but the paired split/step ratios
overlap A/A. Do not assign a precise effect to code layout or to the
flag alone. The final implementation also has a third, cold entry that
only consults the tier on activation, loop and frame boundaries, not on
ordinary fetches. Cold-only decisions do not enter tier_dispatch.

## Browser profile before the new fast paths

Run tiergap with one engine using BLOOD_JS_JIT=profile, then
python3 bench/js/tiergap/profile.py results.json > sites.csv.
JS-STAGE3-SITES.csv contains all nonzero site deltas in one run.
PC is absolute within the page runtime, opcode is expanded for RARE.
A bounded 4096-site hash table has a separate overflow bucket. Ticks
are timestamp-counter units, not ns. Fenced reads immediately before
native return and at the next launcher bracket driver and interpreter
work, including nested work. Not paired if there was no immediate
reentry; timings include profiling overhead. Don't add inclusive
durations of nested calls. Per-reason totals across the 23 kernels:

| Reason | Exits | Paired | Mean ticks/pair |
|---|---:|---:|---:|
| Return |4075554|232217|262.7|
| Unsupported/call |54754352|53500245|849.3|
| Numeric/control |38724505|38723135|274.9|
| Memory |18643083|18643083|339.0|
| Poll |973744|973744|2036.3|

By frequency (% of all exits, including returns):

* react_update: JFCMP 28.1, SCOPED 26.3, SET_SCOPED 5.9, GET 5.7,
  UN 5.5, RET 4.9, strict inequality 4.3, JF 3.5, ENUM_NEXT 2.7.
* react_mount: JFCMP 23.6, SCOPED 23.3, PUT 14.1, RET 8.6,
  SET_SCOPED 5.4, UN 4.9, GET 4.5, strict inequality 2.5,
  BARE_CALL 2.4.
* try_catch: END_TRY 48.9, RESUME 24.6, TRY 24.6. Two deferred
  handlers now survive ordinary native transfers with the owning depth.
* call_method: remainder 37.2, GET 34.0, INVOKE 11.1 and signed
  right shift 10.8. The new guards include positive integer remainder,
  shifts, strict tagged identity, truth tests, scope spills, prototype
  and polymorphic data hits and recorded shape transitions.

## Policy and limitations

A trial is retired after at least 64 side exits if over 10% of its
native attempts missed. Counters follow the executing function across
native transfers. All PC targets and callee metadata are unpublished
before unmapping; surviving callers and suspended frames hold only VM
PCs. Cooldown is 65536 observed edges or calls. Repeated short trials
(<512 attempts) get a shorter 64-event cooldown between outer entries.
The ordinary interpreter runs the remainder of retired activations.
There is no selection by function body, application or source name.

The permission reaches internal calls. Web-native stored callbacks
with a local Off provider still interpret. Isolated worlds, CDP,
worker and frame presence are not vetoes. A cache lease is single-realm:
the activation, function unit and target must match it. Callee metadata
and method epoch/shape checks enforce this during native transfers.
World-specific DOM wrappers and node methods retain the interpreter's
realm and binding checks. Recording coverage bypasses the tier so hits
remain observable. Resumed, async and generator frames stay interpreted;
checkpoint copies exclude all executable state. Checkpointing itself
does not disable later compilation. Switch tables still decline, as
do functions over 65536 code words, large code pools and code-budget
exhaustion. No new native switch, DOM, super, accessor or general
computed-key implementation. String concatenation and complex spread
still rely on ordinary helpers. Never-slower is a goal, not a guarantee.

## Reporter application (Playwright)

Checked out scarabcoder/blood-browser-repo at 33db830, ran npm ci and
added a CDP session and Blood.getJitStats read after stopping the form
timer, before browser.close. Saved text was checked as in the original.
Five alternating cold launches after a warmup, pinned to 4-11,
`node bench.mjs --browser main=/tmp/new0 --browser jit=/tmp/newbaseline --runs 5 --out /tmp/rep4.json`.
Both wrappers exec the same binary with BLOOD_JS_JIT set to 0 or baseline.

| version | plain boot/form/total ms | tier boot/form/total ms |
|---|---:|---:|
| worlds fix, before table reuse |598 / 1318 / 1900|732 / 2682 / 3486|
| also reuse storage and backoff |888 / 1954 / 2831|875 / 2015 / 2896|

All ten measured saves succeeded in each comparison. In the second,
plain stats were zero; baseline median post-form counters: 44,066,423
attempts, 762,013 native calls, 5,691 functions compiled, 95 retirements
and 41.63 ms emission. Before table reuse ~17,467 compilations and
~46.9M attempts. Compare within each pair: host conditions changed
substantially. The final paired median total is still 2.3% slower,
not evidence of an application speedup. The last call-position packing
change for compiler headroom came after this app build.

## Reproduction and checks

* Full builds, no C shim. In addition to regular builds, validate the
  actual application with BLOOD_QUERY_V2_COLD=1 ./install.sh build
  --update-mode off --prefix DIR. The tier cache adds rows to the
  existing vector, not types to Runtime. Packed call positions reuse
  Vec<u64> instead of Vec<(u32,u32)>.
* blood test pkg/engine/js pkg/jsjit: 440 passed. blood check passed.
  jsbench: 29 differential cases plus all 21 non-React scripts with
  sampled exit collections. 107 encoder forms and both templates checked.
  The differential run preceded the cross-turn table-reuse change;
  the standalone warm batch pins its lease throughout.
* Built jsprobe.main separately, used tests/test262/run.py --no-build,
  --jobs 5 --batch 32 and the same paths as stage 2b. Compared
  (path,mode) failures, not just totals: identical 34 failures, 43,091
  passes, 743 skipped with both BLOOD_JS_JIT=0 and baseline. This selects
  tier policy, not unconditional compilation of cold bytecodes. This
  test preceded the final call-position representation change.
