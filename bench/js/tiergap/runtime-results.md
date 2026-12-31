# Blood JS runtime work

Branch boat/blood-browser-js-runtime-allocat-uncj, starting at 4a2ba9d (preserved); no pushes.

## What changed

- 2f2ad85: one reservation for the array and list of a nonempty stack literal or rest parameter, retaining two independently traceable cells; initialize records and six-slot lazy closures once. REST no longer grows lists item by item.
- 13478a0: use existing shared append transitions for new inline string data properties in DEFINE, copy and rest. Replacements, dictionaries and overflow fall back. Pre-size argument vectors and stop copying a dense prefix on a hole.
- 79bc118: short primitive string search and ASCII casing at builtin dispatch, no JS coercions skipped for objects. No changes to the interpreter's INVOKE/GET/PUT caches.
- a4424ee: primitive string-key Map/Set operations use ordered table helpers directly and read cached hashes on flat strings.
- c4ab331: read fixed cell extent directly and avoid tracing already rooted shapes or null list pairs per object. Same GC policy, debt, limit and handed accounting.
- 9d06ee9: predict inline layouts beyond four fields after checking the first JSON record, and size nested array temporaries independently of remaining document length.
- 07df8e8: packed array SPREAD with guarded data methods for both iterator and next, bounded hole preflight, same tick count as append_rest.
- 7a127b7: reuse weak-table probes unless a callback or resize intervened; inspect current ordinary target shape after proxy traps to avoid constructing descriptors for absent/configurable properties.
- a888150, c0cb466: construction, casing, collection, JSON, iterator and proxy regressions.

## Setup

Blood 0.0.21, clang 18, no lld, preinstalled Google Chrome stable 151.0.7922.108. This 8-vCPU guest exposes CPUs 0–7, so the requested taskset mask actually permits CPUs 4–7. Added temporary swap on the disposable machine. The first cold base build was superseded by a concurrent check; discarded it. Retried from a clean git archive of 4a2ba9d in /tmp/orig; same build settings as candidate. Serialized builds and timed runs. No benchmark or recognizer changes in the repo.

    npm ci --prefix tests/cdp
    (cd bench/js && python3 -c 'import run; run.fetch(True)')
    BLOOD_QUERY_V2_COLD=0 ./install.sh build --prefix /tmp/base
    BLOOD_QUERY_V2_COLD=0 ./install.sh build --prefix /tmp/candidate
    taskset -c 4-11 node bench/js/tiergap/tiergap.mjs --engines /tmp/eng.json --ref chrome --out /tmp/full.json
    # repeat with --repeats 6 --out /tmp/more.json

Engine order rotated by tiergap: base (B), candidate (C), chrome, chrome-jitless (J). Both binaries at PREFIX/bin/blood-browser; Chrome at /usr/bin/google-chrome and --js-flags=--jitless for J. Ratios above 1 are slower. Δ is C/B minus 1, so negative means less time. Pooled the per-repeat measurements, not medians of medians. Group rows use geometric means. First-call values on tiny kernels are especially noisy.
## combined

steady (ms/call, median of 9 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|prop_mono|3.21000|3.68333|0.06759|2.20684|+14.7%|1.455|1.669|47.492|54.495|
|prop_poly|0.83056|0.79773|0.07959|1.38596|-4.0%|0.599|0.576|10.436|10.023|
|call_fn|6.64286|5.80000|0.06349|3.10885|-12.7%|2.137|1.866|104.625|91.350|
|call_method|4.20000|3.32000|0.08750|2.53000|-21.0%|1.660|1.312|48.003|37.945|
|closure|2.59375|2.27647|0.07602|0.90488|-12.2%|2.866|2.516|34.117|29.944|
|alloc|3.85714|3.03333|0.01567|2.93571|-21.4%|1.314|1.033|246.097|193.536|
|array_iter|1.16176|1.19783|0.03321|1.17621|+3.1%|0.988|1.018|34.978|36.064|
|array_hof|1.56842|1.74444|0.23771|0.76350|+11.2%|2.054|2.285|6.598|7.339|
|spread|7.76667|8.34000|0.34525|2.86429|+7.4%|2.712|2.912|22.496|24.156|
|try_catch|2.40000|2.85333|1.14258|2.04800|+18.9%|1.172|1.393|2.101|2.497|
|vdom|3.35556|3.38333|0.18251|1.64958|+0.8%|2.034|2.051|18.385|18.537|
|richards|4.02727|4.41000|0.07628|2.62059|+9.5%|1.537|1.683|52.798|57.815|
|deltablue|7.30000|6.93333|0.07080|4.78667|-5.0%|1.525|1.448|103.109|97.930|
|search_regex|27.65000|32.30000|3.33875|14.58000|+16.8%|1.896|2.215|8.282|9.674|
|search_includes|35.00000|33.80000|4.09708|11.42875|-3.4%|3.062|2.957|8.543|8.250|
|search_loop|21.62500|16.53333|3.63577|11.09250|-23.5%|1.950|1.490|5.948|4.547|
|strings|3.55000|4.03077|1.75795|3.03167|+13.5%|1.171|1.330|2.019|2.293|
|map_set|1.72381|1.54545|0.11273|0.49838|-10.3%|3.459|3.101|15.292|13.710|
|json|1.31481|1.16327|0.56933|0.57036|-11.5%|2.305|2.040|2.309|2.043|
|react_update|38.10000|36.25000|1.42500|16.34333|-4.9%|2.331|2.218|26.737|25.439|
|react_mount|18.30000|18.73333|2.49682|10.13500|+2.4%|1.806|1.848|7.329|7.503|
|num_loop|4.62000|4.58000|0.12435|3.89500|-0.9%|1.186|1.176|37.152|36.830|
|num_dense|2.92857|2.52857|0.54542|1.03351|-13.7%|2.834|2.447|5.369|4.636|
|page GM|4.67568|4.57063|0.19768|2.78203|-2.2%|1.681|1.643|23.653|23.122|
|builtin GM|2.00383|1.93512|0.48321|0.95162|-3.4%|2.106|2.033|4.147|4.005|
|react GM|26.40511|26.05923|1.88626|12.87011|-1.3%|2.052|2.025|13.999|13.815|
|numeric GM|3.67831|3.40307|0.26043|2.00637|-7.5%|1.833|1.696|14.124|13.067|

Largest absolute changes in steady time (%)
[('search_loop', -23.55), ('alloc', -21.36), ('call_method', -20.95), ('try_catch', 18.89), ('search_regex', 16.82)]

first (ms/call, median of 9 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|prop_mono|4.10000|4.00000|1.01500|2.17500|-2.4%|1.885|1.839|4.039|3.941|
|prop_poly|2.10000|1.70000|0.63000|1.42500|-19.0%|1.474|1.193|3.333|2.698|
|call_fn|6.50000|6.90000|1.49500|3.13500|+6.2%|2.073|2.201|4.348|4.615|
|call_method|4.50000|4.50000|4.58500|2.57500|+0.0%|1.748|1.748|0.981|0.981|
|closure|2.40000|2.30000|4.14000|2.30500|-4.2%|1.041|0.998|0.580|0.556|
|alloc|4.50000|4.40000|3.66500|5.20500|-2.2%|0.865|0.845|1.228|1.201|
|array_iter|1.20000|1.20000|1.19500|1.41000|+0.0%|0.851|0.851|1.004|1.004|
|array_hof|1.90000|1.90000|1.11500|1.06000|+0.0%|1.792|1.792|1.704|1.704|
|spread|9.80000|9.60000|6.78000|5.48000|-2.0%|1.788|1.752|1.445|1.416|
|try_catch|3.10000|3.30000|2.65500|2.48000|+6.5%|1.250|1.331|1.168|1.243|
|vdom|4.10000|3.80000|1.98000|2.05000|-7.3%|2.000|1.854|2.071|1.919|
|richards|4.60000|4.60000|3.56500|3.42000|-0.0%|1.345|1.345|1.290|1.290|
|deltablue|7.50000|7.90000|4.76000|6.19000|+5.3%|1.212|1.276|1.576|1.660|
|search_regex|33.60000|26.80000|11.89500|19.80500|-20.2%|1.697|1.353|2.825|2.253|
|search_includes|36.40000|38.90000|16.86500|20.43500|+6.9%|1.781|1.904|2.158|2.307|
|search_loop|22.80000|18.70000|12.78000|14.74500|-18.0%|1.546|1.268|1.784|1.463|
|strings|4.60000|4.40000|5.45500|5.16500|-4.3%|0.891|0.852|0.843|0.807|
|map_set|2.10000|2.00000|1.01500|0.80000|-4.8%|2.625|2.500|2.069|1.970|
|json|1.50000|1.20000|0.91500|1.02000|-20.0%|1.471|1.176|1.639|1.311|
|react_update|44.90000|44.50000|15.76000|19.42500|-0.9%|2.311|2.291|2.849|2.824|
|react_mount|19.20000|20.80000|23.24000|17.73000|+8.3%|1.083|1.173|0.826|0.895|
|num_loop|4.70000|5.00000|4.08500|5.60500|+6.4%|0.839|0.892|1.151|1.224|
|num_dense|3.10000|3.20000|1.16000|1.27000|+3.2%|2.441|2.520|2.672|2.759|
|page GM|5.52002|5.32305|3.22571|3.75751|-3.6%|1.469|1.417|1.711|1.650|
|builtin GM|2.43794|2.19392|1.71749|1.61530|-10.0%|1.509|1.358|1.419|1.277|
|react GM|29.36120|30.42367|19.13798|18.55816|+3.6%|1.582|1.639|1.534|1.590|
|numeric GM|3.81707|4.00000|2.17683|2.66802|+4.8%|1.431|1.499|1.753|1.838|

## Generality checks

The same harness with --kernels /tmp/variants.js --only alloc,closure,spread,json,map_set,vdom. Outside the repo, rewrote the counted loops with while and preincrement, renamed the counter and methods, split the spread input into a helper, changed the allocated link name, used a decoder helper for JSON, renamed the set and used a while loop over keys, renamed the virtual node and row builders and used a while loop over renders. The original search_loop and search_includes already express the same search two ways. Variant checksums agreed across engines. Closure, alloc, Map/Set and JSON improved in both forms. Spread and vdom were inconsistent; do not infer general wins there.
## variant

steady (ms/call, median of 3 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|closure|2.54231|2.36250|0.06435|0.89324|-7.1%|2.846|2.645|39.508|36.714|
|alloc|4.25385|3.54444|0.01942|3.09964|-16.7%|1.372|1.144|219.055|182.523|
|spread|9.02500|8.54000|0.39819|3.16500|-5.4%|2.852|2.698|22.665|21.447|
|vdom|2.40000|2.75833|0.11537|1.60058|+14.9%|1.499|1.723|20.803|23.909|
|map_set|1.71364|1.00455|0.11248|0.54563|-41.4%|3.141|1.841|15.235|8.931|
|json|1.42500|1.08929|0.57571|0.54387|-23.6%|2.620|2.003|2.475|1.892|

Largest absolute changes in steady time (%)
[('map_set', -41.38), ('json', -23.56), ('alloc', -16.68), ('vdom', 14.93), ('closure', -7.07)]

first (ms/call, median of 3 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|closure|3.10000|3.10000|4.95000|2.15500|+0.0%|1.439|1.439|0.626|0.626|
|alloc|4.80000|4.70000|3.51000|4.92000|-2.1%|0.976|0.955|1.368|1.339|
|spread|10.80000|9.60000|6.27500|5.15000|-11.1%|2.097|1.864|1.721|1.530|
|vdom|4.10000|4.20000|2.16500|2.08000|+2.4%|1.971|2.019|1.894|1.940|
|map_set|2.10000|1.80000|1.03500|0.82500|-14.3%|2.545|2.182|2.029|1.739|
|json|1.50000|1.30000|1.07500|1.15500|-13.3%|1.299|1.126|1.395|1.209|

## Collector and allocator CPU shares (estimates in %)

Separate pinned runs, same binaries, tiergap --only K --repeats 1 --rounds 180. LD_PRELOAD sampler recorded interrupted instruction addresses via ITIMER_PROF at 1 ms requested interval; matched unique code fragments in compiler ELF objects to stripped executable addresses. Percent of all samples including setup, native code and unmatched addresses, not wall time. GC = collection/mark/sweep/cell_words helpers; allocator = alloc/alloc_slow/ensure_bump/retire/grow_words/new_list/grow_list/new_cell. Construction shown separately (object, array, closure, root shape and scope helpers). Inlined costs stay with callers, notably stack_record in dispatch; some helper symbols not independently identifiable. So these are self-time estimates, not comprehensive attribution. Do not equate fewer allocator samples with having eliminated all of that work.

|kernel|samples B/C|GC B/C|allocator B/C|GC+allocator B/C|construction B/C|dispatch B/C|
|---|---:|---:|---:|---:|---:|---:|
|alloc|1495/1309|30.70/26.28|6.35/1.60|37.05/27.88|1.40/5.19|40.60/50.42|
|closure|1071/944|16.25/12.71|3.92/0.95|20.17/13.66|5.98/8.69|33.61/42.80|
|vdom|1353/1113|10.42/12.76|2.29/0.54|12.71/13.30|0.52/0.90|46.86/53.46|
|react_update|8069/8020|3.28/2.82|0.99/0.95|4.27/3.77|0.29/0.39|74.64/74.86|

React update remains mostly dispatch, outside my allowed edits; the allocator is a small fraction there. VDOM's allocator share fell but GC share rose. Search_loop still spent 31.9% in dispatch and ~6.8% in native_window. Map_set had 27.9% dispatch and ~15.9% native_window. I didn't change native call, frame, iteration callbacks or dispatch machinery.

## Supplemental probes

I did not have the additional programs. I added two local probes to the variant file, --only reducer,proxy. Reducer appends 300 records with array spread and runs 80 map passes toggling selected records with object spread then filters. Proxy increments a proxied counter 2000 times with Reflect forwarding and a WeakMap of Maps of Sets tracking readers. These are not measurements of Vue or the private suite. The reducer improved; proxy did not.
## extra

steady (ms/call, median of 3 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|reducer|5.72857|3.95556|0.46542|1.07697|-31.0%|5.319|3.673|12.308|8.499|
|proxy|2.40588|2.48125|0.74028|1.10683|+3.1%|2.174|2.242|3.250|3.352|

Largest absolute changes in steady time (%)
[('reducer', -30.95), ('proxy', 3.13)]

first (ms/call, median of 3 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|reducer|4.60000|5.40000|2.45000|2.07500|+17.4%|2.217|2.602|1.878|2.204|
|proxy|2.70000|2.70000|1.36500|1.22500|+0.0%|2.204|2.204|1.978|1.978|

## Sensitivity check

To investigate unusually large swings, also ran the same engines on just CPU 4 (taskset -c 4, three repeats). **Not pooled**: this changed Blood native-tier availability (counters report disabled), and Chrome and its subprocesses now contend for one CPU. Page GM changed direction. Map/Set and JSON improved again, but several apparent wins/regressions changed sign. This run does not replace the required 4-11 comparison.
## onecpu

steady (ms/call, median of 3 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|prop_mono|4.22500|3.87000|0.10622|3.85050|-8.4%|1.097|1.005|39.776|36.434|
|prop_poly|3.06154|3.09286|0.07114|1.42357|+1.0%|2.151|2.173|43.035|43.475|
|call_fn|6.61250|6.20000|0.06464|3.11500|-6.2%|2.123|1.990|102.296|95.915|
|call_method|3.50000|3.95556|0.08834|2.50969|+13.0%|1.395|1.576|39.618|44.774|
|closure|2.15652|2.34706|0.07349|0.95277|+8.8%|2.263|2.463|29.343|31.936|
|alloc|3.21250|3.18000|0.01633|3.02750|-1.0%|1.061|1.050|196.742|194.751|
|array_iter|0.80588|1.24375|0.03379|1.20691|+54.3%|0.668|1.031|23.848|36.805|
|array_hof|1.86842|1.80476|0.24521|0.62921|-3.4%|2.969|2.868|7.620|7.360|
|spread|6.88333|7.26000|0.36309|3.02423|+5.5%|2.276|2.401|18.958|19.995|
|try_catch|2.24118|2.95385|1.25468|1.81091|+31.8%|1.238|1.631|1.786|2.354|
|vdom|3.60000|3.39167|0.18186|1.68932|-5.8%|2.131|2.008|19.795|18.650|
|richards|4.54167|4.42000|0.06856|2.73731|-2.7%|1.659|1.615|66.243|64.469|
|deltablue|7.34286|7.53333|0.07556|4.72889|+2.6%|1.553|1.593|97.185|99.706|
|search_regex|32.45000|32.45000|3.58667|13.78000|-0.0%|2.355|2.355|9.047|9.047|
|search_includes|38.50000|31.90000|3.91929|14.36167|-17.1%|2.681|2.221|9.823|8.139|
|search_loop|20.93333|20.20000|3.71150|11.17400|-3.5%|1.873|1.808|5.640|5.443|
|strings|4.25556|3.80000|1.62848|2.99050|-10.7%|1.423|1.271|2.613|2.333|
|map_set|1.69583|1.10571|0.11747|0.51869|-34.8%|3.269|2.132|14.437|9.413|
|json|1.30769|1.08793|0.54676|0.53884|-16.8%|2.427|2.019|2.392|1.990|
|react_update|33.75000|36.00000|1.63412|18.11833|+6.7%|1.863|1.987|20.653|22.030|
|react_mount|17.83333|18.00000|3.15393|12.83625|+0.9%|1.389|1.402|5.654|5.707|
|num_loop|3.60833|4.01000|0.12561|3.95250|+11.1%|0.913|1.015|28.727|31.925|
|num_dense|2.64615|2.69286|0.56233|1.02189|+1.8%|2.589|2.635|4.706|4.789|
|page GM|4.99726|5.15546|0.20484|2.89880|+3.2%|1.724|1.778|24.396|25.168|
|builtin GM|2.11324|1.65962|0.47116|0.94197|-21.5%|2.243|1.762|4.485|3.522|
|react GM|24.53314|25.45584|2.27022|15.25029|+3.8%|1.609|1.669|10.807|11.213|
|numeric GM|3.09002|3.28609|0.26577|2.00973|+6.3%|1.538|1.635|11.627|12.365|

Largest absolute changes in steady time (%)
[('array_iter', 54.33), ('map_set', -34.8), ('try_catch', 31.8), ('search_includes', -17.14), ('json', -16.81)]

first (ms/call, median of 3 repeats)

|kernel|B|C|Chrome|Jitless|Δ|B/J|C/J|B/Chrome|C/Chrome|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|prop_mono|4.10000|4.20000|2.56000|2.31500|+2.4%|1.771|1.814|1.602|1.641|
|prop_poly|2.90000|2.90000|1.61000|1.47000|+0.0%|1.973|1.973|1.801|1.801|
|call_fn|5.60000|7.00000|6.71000|3.53000|+25.0%|1.586|1.983|0.835|1.043|
|call_method|4.30000|3.10000|8.83500|2.61500|-27.9%|1.644|1.185|0.487|0.351|
|closure|2.40000|2.60000|7.47500|3.57000|+8.3%|0.672|0.728|0.321|0.348|
|alloc|3.80000|4.40000|6.29000|13.85500|+15.8%|0.274|0.318|0.604|0.700|
|array_iter|1.20000|1.20000|5.75500|1.48500|+0.0%|0.808|0.808|0.209|0.209|
|array_hof|1.90000|1.90000|1.14500|1.04500|+0.0%|1.818|1.818|1.659|1.659|
|spread|9.50000|9.10000|18.60500|10.64000|-4.2%|0.893|0.855|0.511|0.489|
|try_catch|2.40000|3.00000|5.51500|4.93500|+25.0%|0.486|0.608|0.435|0.544|
|vdom|2.90000|4.10000|4.00500|2.00000|+41.4%|1.450|2.050|0.724|1.024|
|richards|4.90000|4.90000|8.16000|7.94000|-0.0%|0.617|0.617|0.600|0.600|
|deltablue|7.70000|7.80000|14.24500|13.97500|+1.3%|0.551|0.558|0.541|0.548|
|search_regex|30.40000|34.30000|34.13500|47.37000|+12.8%|0.642|0.724|0.891|1.005|
|search_includes|35.70000|35.40000|45.56000|40.96000|-0.8%|0.872|0.864|0.784|0.777|
|search_loop|17.90000|21.40000|37.14000|37.57000|+19.6%|0.476|0.570|0.482|0.576|
|strings|4.80000|4.50000|21.95500|11.21000|-6.2%|0.428|0.401|0.219|0.205|
|map_set|2.00000|1.40000|2.49500|0.77000|-30.0%|2.597|1.818|0.802|0.561|
|json|1.50000|1.20000|0.93000|1.10000|-20.0%|1.364|1.091|1.613|1.290|
|react_update|40.70000|41.60000|24.23000|33.28500|+2.2%|1.223|1.250|1.680|1.717|
|react_mount|22.00000|20.60000|77.73000|59.26500|-6.4%|0.371|0.348|0.283|0.265|
|num_loop|3.70000|4.00000|9.68000|19.41500|+8.1%|0.191|0.206|0.382|0.413|
|num_dense|3.10000|3.00000|1.41500|1.29500|-3.2%|2.394|2.317|2.191|2.120|
|page GM|5.20309|5.53065|7.85220|5.88113|+6.3%|0.885|0.940|0.663|0.704|
|builtin GM|2.43288|1.96264|3.70705|2.11753|-19.3%|1.149|0.927|0.656|0.529|
|react GM|29.92324|29.27388|43.39813|44.41436|-2.2%|0.674|0.659|0.690|0.675|
|numeric GM|3.38674|3.46410|3.70097|5.01422|+2.3%|0.675|0.691|0.915|0.936|

## Tests

- blood check: ok (final tree).
- blood test pkg/engine/js: 437 passed, 0 failed.
- node tests/smoke/smoke.mjs /tmp/candidate/bin/blood-browser --js: 54 passed, 0 failed.
- Pinned test262 3bdf15a6e251c469fea90cc613486b84272785a7: both 43,091 passed, 34 failed, 743 skipped. Compared sets of (path, mode) from failures: symmetric difference empty; all directory counts identical. Both runners exit 1 for the pre-existing failures. Prebuilt candidate probe separately to avoid runner build timeout. Base used the same build command via the runner, pausing parent during memory pressure.

    blood build jsprobe.main -o out/jsprobe
    python3 tests/test262/run.py --no-build --report /tmp/candidate.report --jobs 5 --batch 32 language/expressions language/statements/for language/statements/if language/statements/while built-ins/RegExp built-ins/Array/prototype/map built-ins/Array/prototype/sort built-ins/Array/prototype/filter built-ins/Function built-ins/Object language/statements/class

- Tiergap checksums matched across all four engines on both primary runs. git diff --check clean.

## Unfinished / decisions

**Performance goals not met.** Nine-repeat steady page GM 23.653→23.122 vs Chrome and 1.681→1.643 vs Jitless. No requested kernel reached 1.2 against Jitless here. The 5% regression limit is not satisfied: prop_mono, array_hof, spread, try_catch, richards, search_regex and strings measured >5% slower. Results are noisy even on unrelated kernels: in the first three repeats prop_mono appeared 23% faster and react_update 48% slower; across nine these became 14.7% slower and 4.9% faster. Do not treat the page change as a reliable speedup. I would not merge solely on the strength of the pooled numbers. Recheck on dedicated cores with stable frequencies, bisect the dispatch layout impact (particularly try_catch) and isolate SPREAD from argument materialization before deciding which commits to retain. No benchmark-specific tuning, native tier changes, frame/IC edits or unsafe GC deferral attempted. No source experiments reverted; I discarded the superseded build and excluded the one-core experiment from primary results. I did not address callback regex replacement, Vue itself, lodash or jQuery, and did not obtain a general proxy win.
