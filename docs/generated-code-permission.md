# Permission to enter generated JavaScript (Blood 0.0.21)

**Recommendation:** carry RunGenerated down the ordinary call graph, with explicit interpreter-only fallback at stored callback boundaries. Do not select by frame depth. This gives the compiler a typed entry in dispatch without putting Unsafe, a native address or ambient mutable state in the engine. Not unconditional full coverage: re-entry through a stored native, exotic handler or sync hook runs under Off even if it starts a new job. Revisit those boundaries before counting on acceleration in React. No generated code is run today.

## Evidence and limits

* On 4a2ba9d, `blood show --callers --all --kind calls js.dispatch` found 7,737 transitive callers. With dispatch: 6,096 ordinary signatures, 1,629 tests and 13 mains. Literal full threading **does not typecheck**: 60 second_class_closure diagnostics on the first pass (one bad reference can hide others). Named functions with needs cannot be stored as plain fn; putting needs on the field type itself was a syntax error. Neither a service in a field nor an escaping inline closure solves that. The final change is 6,012 needs rows and 84 callback-local Off providers, plus those tests and roots, 10 new direct package deps. See the single mechanical commit 13fb097. Engine retains caps: [], no Ffi or allow_ffi. The layer is not the worker service.
* Rebase by taking the service and tool changes without the mechanical diff, then running `python3 tools/thread-generated.py` from the root (clean pre-threading sources). It seeds from the compiler graph and iterates residual service_wiring errors, not textual call guesses. Inspect new callback types and any failures; it expects repository-style top-level declarations and closing braces. I used saved graph output, checked diagnostics and adjusted for callbacks, replayed against a clean archive and compared files. Refresh tools/idl/effects.txt after changing generated effects; gen.py reads that exception list since IDL cannot infer reentry. `python3 tools/idl/gen.py --check` passed. Optional tools/idl/test.py failed in its temporary copy: workspace member bench/js missing, before typechecking the fixture.
* Small packages: @indirect fn enter(fp: u64) -> u64, no symbol assignment. Put literal "@indirect" in defining Ffi.symbols. Wildcard passed check but failed build of reachable op. Root must provide std.Unsafe around the extern provider, then the policy layer. Without Unsafe: service_wiring. Outside roots providing Unsafe requires holding it already. In a two-member workspace the root without ffi was refused even with allow_ffi; with Ffi {} both with and without allow_ffi built (also fresh db). Do not extrapolate to external packages; Blood's FFI guide requires allow_ffi or a grant for external deps. App retains its explicit allow_ffi. Consumers of the safe service need neither. No .Unsafe grant in manifests.
* Plain service default did not supply a test. Provide Off in every affected test or at an intervening helper. Plain non-host layers can be provided locally. A bench_one(mut b: std.perf.Bencher) -> u64 with needs checked but blood bench excluded it explicitly; provide locally instead. No matching workspace bench functions reached dispatch. Off mains: bench/js, bench/js/dom, bench/memory; tests/apps, canvas, fetchapi, layout/sites, platform, relayout, sites, test262, wasm. Only app.main supplies Page. Env isn't shareable (layer_service_mismatch); snapshot the permitted modes at the root and check Native.permitted at entry. That mapping probe is not intended per hot call once the tier exists: cache policy at code publication then. The no-argument ABI is provisional; replace it together with the compiler and prove entry lifetime, origin and ABI. Keep the opaque address private.
* Trait and impl methods rejected needs (old_syntax: strictly pure). An ordinary apply(cb: () -> ()) calling cb accepted apply(|| f()) under caller needs, rejected it without. Ask Blood for **effect-bearing stored function types**, e.g. fn(mut Runtime, ...) -> bool needs { RunGenerated }, checked at invocation using the caller's evidence, never capturing a provider's lifetime. This would remove the callback cuts without changing native dispatch to an enum switch. Also useful: test-scope default layers. No language change assumed here.

## Narrow alternative

Measured in a disposable baseline worktree, bench/js/dom with production React 18 + ReactDOM + tiergap kernels as setup; reset counters after setup, count each dispatch instruction fetch by entry == 0 (not fi == 0; ordinary in-VM callees count). Work: __tg.prepare(name); __tg.once(name,1)[1]. Update 7,619 outer vs 5,788,836 nested (0.13% outer, checksum 3900); mount 6,444 vs 1,770,007 (0.36%, checksum 901). Not CPU shares, not a population estimate, and not measurements of Off: nested execution can also come from internal VM calls. A depth-zero-only driver would miss nearly all these bytecodes.

The host would have to split eval_source/eval_program, call_open/apply/execute, module and promise resumption and run_frames/unwind_frames into permission-bearing and refusing paths, or parameterize the driver with a nonescaping callback. Share frame setup, unwind, polling, stack guards and execution semantics; never grant by testing depth alone. Event handlers, script insertion, custom elements, cross-frame calls, observers, promise jobs, conversions and accessors are shared with synchronous native reentry. Tasks may start with a native trampoline. Even a property read by a debugger can run JS. The following is an explicit-entry audit, not a claim that every site is always at depth zero. For implicit entries include the transitive graph (get/set, proxy traps, coercions, iteration, JSON, error formatting etc.); static call sites cannot determine dynamic depth.

Baseline pkg/engine/web:

* bind.blood — call:59, call:169, call:173
* bind_iter.blood — call:65, call:82
* csp_trusted.blood — call:52
* css_sheets.blood — construct:936
* doc_legacy.blood — construct:247
* dom_custom.blood — construct:392, construct:468
* dom_mutate.blood — eval_script:194
* dom_state.blood — call:212
* dom_walk.blood — call:27
* dom_world.blood — apply_here:139
* dom_xpath.blood — call:529
* event_handlers.blood — eval_program:125, call:131, call:265, call:275, call:276
* event_scripts.blood — eval_frame_script:32, eval_external:35, eval_script:37
* frame_nodes.blood — call:149
* frame_operation.blood — call:47
* geom_matrix.blood — construct:316
* html_far.blood — call:113, construct:178, call:187
* html_proxy.blood — call:329, construct:330, call:394
* inspect.blood — run_jobs:466, eval_script:509
* loader_modules.blood — finish_imports:194, finish_imports:204, run_module_program:207
* nav_history.blood — call:568
* nav_locks.blood — call:117, call:129
* observe_intersect.blood — call:247
* observe_resize.blood — call:129
* page_runtime.blood — run_jobs:60, run_jobs:69, eval_script:237, eval_script:239, eval_script:260, call:261, call:272, call:292
* page_timers.blood — eval_script:99, call_open:101, eval_script:144
* stream_pipe.blood — call:103, call:111
* stream_read.blood — call:174, call:240, call:379
* stream_write.blood — call:302
* view_transition.blood — call:57
* win_model.blood — call:90
* win_navigator.blood — call:348, call:356
* win_performance.blood — call:354
* win_priority.blood — call:54
* win_script_url.blood — eval_script:37
* win_tasks.blood — call:25, call:48, call:99
* win_trusted.blood — call:70
* worker_extensions.blood — eval_program:21, call:89
* worker_load.blood — eval_script:141
* worker_runtime.blood — eval_program:317

Baseline pkg/app:

* bidi_channel.blood — eval_script:37, call:44
* bidi_values.blood — construct:38
* cdp_console.blood — eval_script:41, eval_script:50
* cdp_objects.blood — call:377
* cdp_runtime.blood — eval_script:56, eval_script:61, call:70
* control_extensions.blood — eval_script:258
* control_script.blood — call:253, eval_script:340, eval_script:354, call:355
* script.blood — call:79, run_jobs:81, call:82, eval_script:113
* tools_page.blood — eval_script:250

## Verification

* Blood 0.0.21, clang 18, no lld, Linux x86-64, 8 vCPU, 15 GiB RAM. First base build killed under memory pressure. Added swap. Successful clean app builds via ./install.sh build --prefix /tmp/{base,candidate}: 14:47 vs 15:04 wall, 29:00 vs 35:10 user CPU, binaries 29,751,680 vs 31,349,120 bytes. Not a controlled build-speed delta: base overlapped diagnostic and instrumentation work, swap substantial. No benchmark overlapped builds.
* blood check OK. blood test pkg/engine pkg/app pkg/jsjit: 1,978 passed. blood test pkg/engine/js: 433 passed including 49 cached. node tests/smoke/smoke.mjs /tmp/candidate/bin/blood-browser --js: 54 passed.
* Built jsprobe.main separately on each side (runner's 300s build limit too short), then python3 tests/test262/run.py --no-build --report FILE --jobs 5 --batch 32 language/expressions language/statements/for language/statements/if language/statements/while built-ins/RegExp built-ins/Array/prototype/map built-ins/Array/prototype/sort built-ins/Array/prototype/filter built-ins/Function built-ins/Object language/statements/class. Same pinned tests and skips.
* taskset -c 4-11 node bench/js/tiergap/tiergap.mjs --engines /tmp/engines.json --ref chrome --out FILE. CPUs 0–7 available so effective 4–7. Chrome stable 151.0.7922.108. Two invocations of three rotating repeats. No compiler, specialization or optimization introduced intentionally; do not claim a general speedup from machine code layout or noisy timing differences. No extra computation variant tested. Kernel timings below are ms.
* test262: 43,091 passed, 34 existing failures, 743 skipped on both sides; failure (path, mode) symmetric difference empty.

Steady page geometric means (combined across both runs):
* base 22.517× chrome 1.696× chrome-jitless 1.000× base
* candidate 20.869× chrome 1.572× chrome-jitless 0.927× base

Largest absolute percentage changes, steady, combined:
* try_catch: -23.1%
* array_iter: -22.2%
* richards: -14.7%
* search_loop: -14.6%
* strings: -11.3%

# Invocation 1

## Steady state, ms per kernel call (median of repeats)
| kernel | base | candidate | chrome | chrome-jitless | checksums |
|---|---:|---:|---:|---:|---|
| prop_mono | 3.45 | 2.87 | 0.0540 | 2.02 | agree |
| prop_poly | 0.7915 | 0.7236 | 0.0588 | 1.03 | agree |
| call_fn | 5.39 | 4.14 | 0.0504 | 2.76 | agree |
| call_method | 3.45 | 2.76 | 0.0746 | 2.23 | agree |
| closure | 2.32 | 1.89 | 0.0617 | 0.8440 | agree |
| alloc | 3.11 | 2.34 | 0.0131 | 2.31 | agree |
| array_iter | 1.10 | 0.6823 | 0.0285 | 0.9324 | agree |
| array_hof | 1.61 | 1.43 | 0.1975 | 0.6722 | agree |
| spread | 7.32 | 6.82 | 0.3529 | 1.99 | agree |
| try_catch | 2.68 | 1.69 | 1.10 | 1.86 | agree |
| vdom | 3.25 | 2.82 | 0.1589 | 1.36 | agree |
| richards | 3.87 | 2.85 | 0.0680 | 2.34 | agree |
| deltablue | 5.79 | 6.25 | 0.0638 | 4.47 | agree |
| search_regex | 21.3 | 23.1 | 3.19 | 14.2 | agree |
| search_includes | 24.3 | 26.2 | 3.85 | 12.9 | agree |
| search_loop | 19.5 | 14.8 | 3.41 | 7.61 | agree |
| strings | 3.41 | 2.78 | 1.79 | 2.84 | agree |
| map_set | 1.23 | 1.24 | 0.0995 | 0.4648 | agree |
| json | 1.10 | 0.9850 | 0.5017 | 0.4972 | agree |
| react_update | 27.5 | 25.8 | 1.39 | 15.8 | agree |
| react_mount | 15.6 | 12.9 | 2.47 | 8.33 | agree |
| num_loop | 3.74 | 3.33 | 0.1114 | 3.31 | agree |
| num_dense | 1.94 | 2.39 | 0.5035 | 0.8975 | agree |

## First call, ms (median of repeats)
| kernel | base | candidate | chrome | chrome-jitless |
|---|---:|---:|---:|---:|
| prop_mono | 4.10 | 3.50 | 1.02 | 2.08 |
| prop_poly | 1.10 | 1.00 | 0.6300 | 1.37 |
| call_fn | 6.40 | 4.40 | 1.60 | 2.69 |
| call_method | 3.80 | 3.60 | 1.74 | 2.18 |
| closure | 2.30 | 2.20 | 2.45 | 2.41 |
| alloc | 3.90 | 4.00 | 4.31 | 4.39 |
| array_iter | 1.00 | 1.20 | 1.36 | 1.21 |
| array_hof | 1.50 | 1.80 | 1.11 | 0.9050 |
| spread | 9.30 | 7.80 | 5.39 | 4.53 |
| try_catch | 2.70 | 2.10 | 2.64 | 2.23 |
| vdom | 4.20 | 4.00 | 2.50 | 1.62 |
| richards | 3.80 | 2.80 | 2.76 | 2.72 |
| deltablue | 6.60 | 7.30 | 3.98 | 5.15 |
| search_regex | 19.1 | 27.2 | 13.0 | 21.4 |
| search_includes | 35.3 | 24.0 | 20.2 | 18.5 |
| search_loop | 16.9 | 13.6 | 10.1 | 14.6 |
| strings | 4.10 | 4.30 | 8.04 | 4.15 |
| map_set | 1.70 | 1.80 | 0.8900 | 0.7250 |
| json | 1.30 | 1.20 | 1.41 | 1.06 |
| react_update | 40.4 | 31.4 | 14.0 | 26.0 |
| react_mount | 20.0 | 19.7 | 27.9 | 17.0 |
| num_loop | 4.00 | 2.90 | 4.40 | 4.08 |
| num_dense | 2.90 | 2.70 | 0.9950 | 0.7650 |

## Steady state: geometric mean of time relative to chrome (lower is better)
| group | kernels | base | candidate | chrome | chrome-jitless |
|---|---:|---:|---:|---:|---:|
| page | 16 | 24.4 | 20.4 | 1.00 | 13.9 |
| builtin | 3 | 3.73 | 3.36 | 1.00 | 1.95 |
| react | 2 | 11.2 | 9.84 | 1.00 | 6.21 |
| numeric | 2 | 11.4 | 11.9 | 1.00 | 7.28 |

## First call: geometric mean of time relative to chrome (lower is better)
| group | kernels | base | candidate | chrome | chrome-jitless |
|---|---:|---:|---:|---:|---:|
| page | 16 | 1.58 | 1.46 | 1.00 | 1.14 |
| builtin | 3 | 0.9650 | 0.9730 | 1.00 | 0.6824 |
| react | 2 | 1.44 | 1.26 | 1.00 | 1.07 |
| numeric | 2 | 1.63 | 1.34 | 1.00 | 0.8449 |



# Invocation 2

## Steady state, ms per kernel call (median of repeats)
| kernel | base | candidate | chrome | chrome-jitless | checksums |
|---|---:|---:|---:|---:|---|
| prop_mono | 3.66 | 3.73 | 0.0725 | 2.18 | agree |
| prop_poly | 1.04 | 1.15 | 0.0785 | 1.42 | agree |
| call_fn | 6.11 | 6.29 | 0.0609 | 2.85 | agree |
| call_method | 3.68 | 4.18 | 0.0869 | 2.32 | agree |
| closure | 2.37 | 2.70 | 0.0908 | 0.9794 | agree |
| alloc | 3.64 | 3.84 | 0.0134 | 3.51 | agree |
| array_iter | 1.12 | 1.10 | 0.0309 | 1.27 | agree |
| array_hof | 1.57 | 1.71 | 0.2699 | 0.6871 | agree |
| spread | 8.40 | 7.50 | 0.4360 | 3.40 | agree |
| try_catch | 2.81 | 2.63 | 1.33 | 2.09 | agree |
| vdom | 3.42 | 3.63 | 0.2539 | 1.85 | agree |
| richards | 3.92 | 3.87 | 0.0739 | 2.54 | agree |
| deltablue | 5.98 | 6.82 | 0.1316 | 4.61 | agree |
| search_regex | 29.7 | 32.3 | 4.14 | 15.0 | agree |
| search_includes | 35.8 | 31.0 | 6.09 | 14.5 | agree |
| search_loop | 22.2 | 21.3 | 4.22 | 10.3 | agree |
| strings | 4.06 | 3.91 | 1.74 | 3.75 | agree |
| map_set | 1.42 | 1.61 | 0.1109 | 0.5914 | agree |
| json | 1.36 | 1.25 | 0.5433 | 0.5588 | agree |
| react_update | 35.5 | 37.1 | 1.70 | 19.1 | agree |
| react_mount | 17.9 | 19.5 | 3.08 | 12.1 | agree |
| num_loop | 4.01 | 4.26 | 0.1218 | 3.63 | agree |
| num_dense | 2.61 | 2.56 | 0.4984 | 1.03 | agree |

## First call, ms (median of repeats)
| kernel | base | candidate | chrome | chrome-jitless |
|---|---:|---:|---:|---:|
| prop_mono | 3.60 | 3.70 | 2.00 | 1.51 |
| prop_poly | 1.90 | 2.00 | 1.32 | 1.15 |
| call_fn | 5.50 | 6.90 | 3.52 | 3.78 |
| call_method | 4.00 | 3.90 | 4.01 | 2.53 |
| closure | 2.60 | 2.50 | 8.18 | 2.35 |
| alloc | 4.50 | 5.40 | 9.90 | 5.15 |
| array_iter | 1.70 | 1.00 | 1.33 | 1.26 |
| array_hof | 1.80 | 1.80 | 1.11 | 0.8800 |
| spread | 9.40 | 9.50 | 7.98 | 5.63 |
| try_catch | 2.80 | 2.60 | 6.73 | 3.18 |
| vdom | 5.50 | 4.50 | 3.90 | 2.46 |
| richards | 3.80 | 4.00 | 6.33 | 4.68 |
| deltablue | 6.90 | 6.70 | 7.70 | 6.09 |
| search_regex | 30.4 | 34.7 | 14.6 | 24.8 |
| search_includes | 38.6 | 37.0 | 20.3 | 23.1 |
| search_loop | 26.0 | 21.6 | 19.1 | 18.6 |
| strings | 4.40 | 5.40 | 7.65 | 4.51 |
| map_set | 2.20 | 2.60 | 2.12 | 0.7750 |
| json | 1.50 | 1.50 | 1.07 | 1.55 |
| react_update | 47.2 | 48.1 | 24.5 | 28.3 |
| react_mount | 30.1 | 21.1 | 28.8 | 28.3 |
| num_loop | 6.00 | 9.20 | 3.92 | 12.2 |
| num_dense | 2.80 | 3.20 | 1.20 | 1.13 |

## Steady state: geometric mean of time relative to chrome (lower is better)
| group | kernels | base | candidate | chrome | chrome-jitless |
|---|---:|---:|---:|---:|---:|
| page | 16 | 20.8 | 21.4 | 1.00 | 12.7 |
| builtin | 3 | 4.21 | 4.22 | 1.00 | 2.28 |
| react | 2 | 11.0 | 11.7 | 1.00 | 6.63 |
| numeric | 2 | 13.1 | 13.4 | 1.00 | 7.84 |

## First call: geometric mean of time relative to chrome (lower is better)
| group | kernels | base | candidate | chrome | chrome-jitless |
|---|---:|---:|---:|---:|---:|
| page | 16 | 1.06 | 1.03 | 1.00 | 0.7567 |
| builtin | 3 | 0.9423 | 1.07 | 1.00 | 0.6791 |
| react | 2 | 1.42 | 1.20 | 1.00 | 1.07 |
| numeric | 2 | 1.89 | 2.50 | 1.00 | 1.71 |


The relative page result reversed across invocations (about −16% then +3%). No reliable slowdown or speedup established. Checksums agreed throughout. The compiler may emit different code when the currently unused permission is exercised; remeasure then.

Commits: ff17259 service and stub; 37e8a61, 8006109 threader and policy; 13fb097 mechanical changes; 82543a7 IDL; 081a2f4 regeneration hardening. No push.
