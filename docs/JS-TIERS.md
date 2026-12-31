# A baseline for register bytecode

This is a **bench-only** Linux x86-64 experiment. It does not install code
in a page. The older packet worker is independent. A browser comparison
therefore measures regressions, **not** the benefit of this compiler.

    blood build jsbench.main -o /tmp/jsbench
    taskset -c 4-11 /tmp/jsbench baseline file.js 20
    taskset -c 4-11 /tmp/jsbench transition
    taskset -c 4-11 node bench/js/baseline.mjs /tmp/jsbench 20

The script should evaluate to an ordinary zero-argument function returning
a repeatable numeric checksum. Setup runs once. Three interpreted calls
populate property sites. We compile once, then alternate one interpreted
and one baseline call on the same heap. Don't use this as a differential
tester for scripts whose results depend on the call number. Output columns:
checksum, interpreter and baseline ns/call, total compile ns (emission and
fixups only), static instruction count, native bytes, dynamic instruction
attempts, then exits by reason. Counts are totals across baseline calls.
The transition microbenchmark measures a dependent loop of indirect calls
to a two-instruction function, not the cost of JS semantics or a GC poll.

## ABI

Blood 0.0.21 expands each mutable slice into a pointer followed by a
64-bit length, including on an indirect call. Value has an explicit
single-word FFI representation. The typed entry declaration lives in the
bench package because jsjit cannot depend on engine. The bench provides
the executable-memory service; the engine holds no such authority.

* RDI, RSI: start and length of the live frame's register window. RSI
  becomes scratch after entry. RDX, RCX: heap base and length in words.
* R8: fuel. R9: pointer to the three-word control slice (its length is
  the unused seventh argument). RAX, RSI, R10, R11, XMM0 and XMM1 are
  scratch. No native stack frame, calls or callee-saved registers.
* RAX on return: absolute bytecode word PC in the high 32 bits, reason
  in bits 24..31 and remaining fuel below that. Reasons: 0 RET, 1
  unsupported, 2 numeric/control guard, 3 memory guard, 4 poll. A poll
  exits **before** the charged instruction, while fuel is at most one.
  The driver executes the complete operation, including the decrement,
  safepoint, poll and refuel. No half-written increment is replayed.
* Entry at any decoded instruction is mapping + labels[pc - start].
  Operand words are not entry points. Unsupported switch tables refuse
  compilation. All values needed beyond a bytecode boundary live on the
  interpreter stack or heap. Slice borrows end before every slow path;
  the next entry reacquires both bases after possible growth or GC.
  The ordinary frame records, stack top and handlers remain the GC roots.

## Trust boundary

The bytecode and metadata are produced by the engine, not supplied by
a page. A plan belongs only to its warmed function and runtime. Register
slots are range-checked at emission; encoded displacements fit signed
disp32. Heap references are zero-extended indexes. Address arithmetic
widens before addition and compares the resulting index unsigned with
RCX before dereference. The control buffer is a separate, fixed three-word slice.
Neither executable pointers nor native data pointers are JS values.
Publication uses private anonymous RW memory followed by RX, never RWX;
the owner unmaps after the last return. Other targets need their own ABI,
mapping policy and instruction-cache synchronization.

Own property offsets come from the interpreter's four-entry cache, not
from observed values. Skip watched prototype addresses, spill offsets and
read-only writes. Array length has its own class guard. Dense access
checks class, integer index, list length, hole and (on stores) frozen bit.
Integer overflow, possible negative zero on multiply, unordered SSE results
and non-numbers leave before commit. The slow path uses engine operations,
including binary, slow_op, get and assign_property. A subset of calls
pushes a real frame and runs the callee interpreted. Complex control
transfers and operations without a safe single-step adapter resume the
interpreter for the rest of the activation. Those instructions after the
handoff, and interpreted callees, are **not** counted as native attempts.

## Next steps

Factor the opcode bodies out of dispatch into a shared single-step API
rather than maintaining adapters. Keep generators, async, debugger,
cross-realm and unusual entries interpreted until their hooks and unwind
protocol are shared. Before browser integration we also need permission
plumbing, hotness and eviction budgets, invalidation on code/realm
teardown, and differential tests with forced collection at exits.

With a fixed frame array, guard callee identity/kind, realm, depth and
both stack capacities. Save caller continuation PC and destination, fill
the normal argument window, base, environment, receiver, handler depth
and new.target, publish depth/top, then jump to a trusted entry. RET
checks flags and pending cleanups, places the result in the caller's
destination, restores depth/top and jumps to its continuation. On any
miss return to Blood with those same records. No parallel native call
stack or native return address in a JS-visible slot. Coverage and poll
charges must match the ordinary path.

Before optimizing, measure exit frequencies, reduce duplicate cold
stubs and remove instrumentation from timed production code. An optimizing
tier can specialize hot basic blocks using observed types/shapes, with
deoptimization maps back to these same PCs and stack slots and explicit
safepoints for live references.

## Stage 2a: integration contract

The baseline entry now requires **three** u64 control words. Word 0 counts
attempted instructions. Words 1 and 2 hold a single deferred handler: zero
or the absolute TRY/FINALLY PC plus one, and the saved environment bits.
END_TRY consumes that record only if present. A nested push or an unmatched
pop exits. Before doing anything that might allocate, poll, throw, unwind
or inspect the frames, materialize any pending record into rt.handlers
and clear word 1. This includes RET. No managed value may survive only
in word 2 over a safepoint. Negative fuel goes in as zero; the driver
preserves the original debt until the polling operation actually executes.

### Frame provider checklist

* Publish the exact ABI size, alignment, field offsets and flag constants
  for a contiguous nonmoving-within-entry frame slice. Include a layout
  version in the code-cache key. Use word-index u32 fields for window,
  args (first actual), argc, base, absolute destination, PC (next word),
  func, first_site, handler depth, realm and caller_realm; specify flags
  width, padding, the aligned boxed new_target and NIL window sentinel.
  No native continuations in frames. Supply an offset test for every
  field against the actual Blood layout; don't infer offsets from source.
* Give entry the full stack and frame capacities, separate live top and
  frame count (not last index), entry floor, max stack and both normal
  and recursion-guard depth limits. Root scanning must stop at live top
  and count. Publish new top/depth together before returning to Blood;
  never hand off a partially initialized frame. All additions widen and
  check both logical limits and physical lengths before addressing.
* For ordinary same-realm calls, expose trusted callee metadata (register
  count, prefix, start, first site, strict/receiver and kind flags, code
  generation). Save the caller PC after decoding, preserve its arguments,
  initialize r0..4, copy min(prefix,argc) parameters and enter at
  start+copied. Guard before charging; charge exactly once. Leave lazy
  compilation, coverage/debug hooks, receiver conversion, constructors,
  async/generators, tail windows, handlers and realm changes to Blood.
  RET requires flags zero, NIL window and unchanged handler depth. At the
  entry floor return to Blood, never pop the embedding caller. Otherwise
  check caller destination and continuation, store result, restore top,
  count and realm, and resolve the continuation by (func,PC,generation).

### Permission provider checklist

* Provide an explicitly authorized synchronous indirect operation with
  the ABI of jsbench.Enter.run: fp:u64, mut [js.Value], mut [u64], fuel:u64,
  mut [u64] -> u64. Slices expand to disjoint pointer/length pairs. Require
  a checked control length >=3. The old jsjit.Code.run probe lacks this
  final argument and is **not** a baseline entry. Do not retain a borrow
  after return. Reacquire views after every potentially moving operation.
* Dispatch needs a no-permission/interpreter-only option on all targets
  and a trusted lookup returning a pinned RX code lease for the current
  realm/function/generation and validated instruction boundary. Release
  only after return, never while a native continuation can reach it. Keep
  publication (RW then RX), invalidation and reclamation separate from
  execution. Denial or mapping failure must fall back before mutation.
* Native calls require a **versioned second ABI**, not a change to the
  first: pass full stack, heap, frames, trusted function/entry metadata
  and mutable live counters as distinct bounded views. Add handler view
  only with an agreed layout. Keep executable targets separate from JS
  storage. Until that exists, exit at calls and use the interpreter.
  The driver needs a one-op resume API including exceptions, safepoints,
  debugger and coverage; currently some operations hand off permanently.

### Reproducing the census

Run from the root with a clean tree and no simultaneous build. Fetch
fixtures as in the tiergap README. Run python3 bench/js/count.py then
python3 bench/js/all.py /tmp/countbench 1. The generator temporarily
appends a differently named counting copy to baseline.blood and restores
the two bench sources on exit. It never writes interpreter.blood.
Run python3 bench/js/all.py BIN 10 for ordinary timings. The census
includes frames pushed inside that dispatch loop but not independent
interpreter entries made by natives. See JS-STAGE2A.md for limitations.
