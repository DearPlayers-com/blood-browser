# Experimental optimizing tier (Linux SysV x86-64)

This is the native continuation of [JS-OPT.md](JS-OPT.md), rebased onto
the integrated ABI at 9b65c46. It is not default-on. Use only with trusted
test inputs until the emitter, bounds proofs and lifetime rules have had
independent review. There is no embedded external JS engine.

    export BLOOD_QUERY_V2_COLD=1
    ./install.sh build --update-mode off --prefix /tmp/opt-release
    BLOOD_JS_JIT=opt /tmp/opt-release/bin/blood-browser
    blood build jsbench.main -o /tmp/optjs
    /tmp/optjs opt kernel.js 16
    /tmp/optjs baseline kernel.js 16

The unmodified interpreter arms and baseline assembler remain the semantic
fallback. The three hooks in tier_driver.blood initialize the extra rows,
choose an entry after the normal baseline heat logic and consume auxiliary
exit data before GC. RunGenerated adds an optimizing permission bit. The
app and bench roots gate publication as for the baseline. The application
checks mode, platform, architecture and Native.permitted(). No new types,
fields or collection types are reachable through Runtime, Host or Page.
The existing Vec<Vec<u64>> tier cache owns the extra packed data. The
graph, live ranges and code buffer are temporary compiler-side data only.

## Optimization

* Phi propagation follows mutually forwarding components; use the proof
  only when all incoming seeds agree. Checked additions can preserve
  non-negativity on the success edge. A dominating signed comparison
  proves headroom for an increment and, against the same dense receiver's
  length, an upper bound on the index. The dense guard checks that the
  length fits the list and the signed domain. Hoist length and elements
  base, but never across a possible resize or re-entrant mutation.
* Eliminate OR with zero on an int32. Compare the tag halves of an integer
  pair in one guard. For a one-use pair with the same snapshot as checked
  add/sub, combine mismatch bits with signed overflow via CMOVO: overflow
  implies a nonzero RHS. This is one conditional exit, not zero work.
  Polymorphic own reads dispatch over up to four live Site alternatives.
  An atom comparison that cannot establish string identity exits. Nullish
  tests respect the document.all exception.
* In addition to straight-line expansion, opt_expand.blood can if-convert
  pure acyclic script code. It follows actual decoded branches and guarded
  observed call targets with budgets of 96 instruction visits, depth three,
  eight dynamic calls and 64 registers per callee. Arms must have equal
  fuel cost. Select merges their results. Facts from a signed comparison
  refine the selected arms and can bound a loop-carried result. No pattern
  matching against the text of the JS program or a named kernel.
* If-converted code speculates **before** charging the call or committing
  effects. Misses, including a miss on a speculatively evaluated untaken
  arm, replay the original caller bytecode. The ordinary straight-line path
  instead supports an already entered callee and linked fallback states.
  Other calls are terminal transfers to the baseline or step dispatcher.
* The native-only liveness pass keeps ABI registers 0..4, follows branches
  backwards, treats unknown reads conservatively and skips pruning around
  handlers. It leaves dead registers in their original VM homes. Do not
  run these pruned maps through the reference evaluator, which uses
  post-branch maps during polls. An optimized poll exits **before** its
  charged instruction.

## Allocation, entry and exits

Linear scan uses reverse postorder positions. Phi sources are read at the
predecessor end; phi definitions on one edge are simultaneous. Extend
intervals across backedges, including all snapshot uses. Use RBX, RBP,
R12–R15 and XMM2–15; floating intervals use SSE, and free XMM lanes can
hold GP bits. RAX, RSI, R10, R11, XMM0 and XMM1 are selector scratch.
Constants rematerialize and inputs remain in immutable RDI-relative
homes. Compatible boxes, checks and phis can share an unboxed location.
Native stack space contains reusable spills and a disjoint parallel-copy
range. Bail out of compilation above 3072 bytes of temporary stack space.
Restore the saved mask and RSP before a return or tail jump.

The launcher, stack/heap bounds, descriptor layout, poll packet and mapped
code ownership are those of [JS-TIERS.md](JS-TIERS.md). RDI points to
the current register window, RDX/RCX describe the heap, R8 holds fuel and
R9 the control slice. No call, allocation or collector runs inside the
optimized borrow. A successful dense range proof covers the list payload;
a recorded inline offset depends on the checked receiver shape. Signed
int32 operations use dword results. Double operations canonicalize NaNs;
boxing compares round-trip bits so -0 survives. Checked remainder handles
zero and avoids the trapping signed division case. Unhandled instructions
or unsupported address forms do not cause unchecked execution.

Guard exits materialize tagged registers, staging overlapping original
homes first. The return is the same PC/reason/fuel word the baseline
uses. For an entered inline child, first save its registers into the
control slice, then restore the caller's suspended call window and PC.
After releasing the borrow, push_frame performs normal prefix, destination,
realm and frame setup and the driver restores child registers and PC
before any collection. A generic operation/RET can instead tail jump to
the original baseline address, with the same ABI and no native return
address in the JS stack.

### Packed ownership and feedback

Rows 0–4 are the baseline rows. Row 5 backs up baseline targets, row 6
packs heat and failure counts by PC, and row 7 holds six-word observation
records: function/PC, mode, target, function number and two operands.
Control 35 enables selection, 36–41 identify guard failure, 42–46 and
64–127 describe an inlined child, 47 counts optimized entries, 48–49
hold the frame floor and stack limit. Words 50–56 count compilation ns,
attempts, plans, covered bytecodes, emitted bytes, spills and misses.
57–61 support validation and exit accounting; 63 requests warming the
continuation of an inlined call that polled. Validation mode 1 reserves
additional per-PC visit counts, mode 2 forces cold entry but keeps normal
baseline chaining.

Compilation is synchronous. Four hot observations at a mapped PC trigger
an attempt in normal mode. There is an early cycle filter; candidates
without an emitted cycle or guards stay in the baseline. Region entries
may start in the middle of a loop. A failed guess restores the old target
and trains the site, with a maximum of three failures at an entry. Keep
retired mappings until normal tier release, because another continuation
can still reference them. The generator and allocator use no authority;
publication remains RW then RX through RunGenerated. Background compilation
would require immutable snapshots and a generation check at installation.

## Reproduction

    blood check
    blood test pkg/engine/js pkg/jsjit
    python3 bench/js/encodings.py
    python3 bench/js/opt-encodings.py
    node tests/smoke/smoke.mjs /tmp/opt-release/bin/blood-browser --js
    (cd bench/js && python3 -c 'import run; run.fetch(True)')
    python3 tests/opt/run.py --extra
    python3 tests/opt/exits.py
    python3 tests/opt/sample.py
    npm ci --prefix tests/cdp
    taskset -c 4-11 python3 bench/js/opt.py /tmp/optjs --browser /tmp/opt-release/bin/blood-browser --out /tmp/paired

Only run one temporary test-package generator at a time. The stress
driver compiles eligible continuations eagerly and turns on the integrated
forced-collection policy (first three eligible exits and then every 4096,
not while GC is forbidden). It requires real native entries. The midpoint
driver checks that a guard exits in a block whose PC was visited repeatedly.
The first speculative property plan can be restricted to the primary
shape to simulate an unseen shape. The 30 extra source variants vary live
window pressure, numeric representation and heap references; values are
used again after the miss. The test262 probe is generated separately to
keep indirect execution out of the regular probe's permission manifest.
It uses the original one-second deadline, force-compiles at first entry
and uses the actual baseline continuation convention, not the diagnostic
compile-every-PC mode.

## Guard pressure and differential results

All 21 public non-React functions and the two existing Richards microtests
matched by SameValue in the reference, IR and forced native executions.
The two Octane wrappers run the actual fixture bodies. The private trace
also enters optimized IR inside nested JS frames. All 37 original and 30
extra cases registered a repeated-PC machine miss and matched. These are
observable checksum and targeted state tests, not heap equivalence proofs.

Use the counting method in [JS-OPT.md](JS-OPT.md): baseline models tag,
shape and class tests on actual operands. The raw and optimized IR counts
weight guard nodes by observed PC visits, divided by executions of the
most frequent backward branch. One polymorphic node can compare multiple
shapes, one pair test can check two tags, and one dense guard includes
several conditions. Nullish tests are semantic comparisons, not speculative
guards. Thus these are **not** machine-branch counts, or a speedup factor.
Slow counts call/generic nodes, not their cost. Rebuilding after failure,
OSR and transitive VM handoffs can change coverage substantially. A dash
means no observed bytecode loop, not zero checks. Native entries in this
table are the diagnostic forced run, not normal tier selection.

|Kernel|Result|Turns|Baseline|Raw|After|Slow|Native entries|Misses|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|prop_mono|60720000|40000|26.00|29.00|5.00|0.00|157|0|
|prop_poly|19980000|40000|15.50|18.00|4.00|0.00|157|0|
|call_fn|1000000|40000|4.00|34.00|1.00|0.00|1094|0|
|call_method|3063136|20000|13.00|26.00|16.00|1.00|123416|4|
|closure|12520000|5000|10.00|14.00|6.00|4.00|90021|1|
|alloc|400060000|20000|24.00|25.00|11.00|3.00|60079|0|
|array_iter|9560420|20000|16.34|7.33|4.00|3.00|60099|0|
|array_hof|12255741|4|11.50|20.75|14.50|8.00|37|0|
|spread|4519500|3000|14.00|15.00|7.00|18.00|174002|2|
|try_catch|196863306|20000|6.05|10.95|4.98|5.98|141352|2|
|vdom|299886|6303|8.00|14.00|10.00|1.00|70439|16|
|richards|1|10671|13.46|6.23|3.62|1.62|125713|31|
|deltablue|1|12160|3.02|5.02|3.01|3.01|288472|50|
|search_regex|1025502576|50|12.00|15.00|8.00|3.00|164|0|
|search_includes|1025502576|50|12.00|15.00|8.00|3.00|162|0|
|search_loop|1025502576|32370|16.64|15.76|9.32|2.00|144572|0|
|strings|332751|3000|47.50|65.67|34.33|15.00|69501|9|
|map_set|1000390|4000|12.01|17.01|10.01|3.12|14516|4|
|json|81939|0|-|-|-|-|7|1|
|num_loop|840003|200000|6.67|10.00|1.00|0.00|784|2|
|num_dense|346621|0|-|-|-|-|7|0|
|richards_fill|12|40000|19.08|24.08|6.00|0.00|198|0|
|richards_walk|400|39600|3.03|1.01|1.01|0.00|157|0|

The six requested pressure thresholds are met on this schedule. In
particular, the two observed calls in call_fn expand into a guarded,
if-converted expression. The remaining Room guard covers fuel and stack
headroom. The iterator still has slow steps. The list walk has a nullish
test and exits the inner loop before the final backwards branch. The
first accumulator overflow in num_loop still exits. Do not equate any
of these counts with fully optimized execution in a browser.
