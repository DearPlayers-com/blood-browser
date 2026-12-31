// Final expression is the checksum (jsbench, or node -p). regexp.py selects one row.
(function () {
  const cases = [
    /Error/, /error/i, /[A-Z][a-z]+/, /\d+/, /warn|Error|debug/, /^Error/m,
    /\d{2,4}/, /\w+:\d+/, /E.*?:/, /(Error):(\d+)/, /(?<key>Error):(?<id>\d+)/,
    /(\d)\1/, /Error(?=:)/, /(?<=:)42/, /\p{Lu}/u, /Error/y, /\d/g,
    /Error/g, /\s+/, /Error/g, /[&<>"]/g, /(Error):(\d+)/g, /Error/g,
    /[a-z]+:Error/, /Error$/, /error/i
  ];
  function contains(rx, value) { return rx.test(value); }
  function run(k) {
    const rx = cases[k];
    let sum = 0;
    for (const size of [0, 256]) {
      const pad = 'abc.'.repeat(size);
      for (const hit of [false, true]) {
        const s = hit ? 'Error:422 &\n' + pad + 'abc:Error' : pad + 'abc.xyz';
        let left = size ? 120 : 1500;
        while (left--) {
          if (k === 15) { rx.lastIndex = 0; sum += +rx.test(s); }
          else if (k === 16) { while (rx.test(s)) sum++; }
          else if (k === 17) sum += (s.match(rx) || []).length;
          else if (k === 18) sum += s.split(rx).length;
          else if (k === 19) sum += s.replace(rx, 'x').length;
          else if (k === 20) sum += s.replace(rx, x => x + x).length;
          else if (k === 21) { for (const m of s.matchAll(rx)) sum += m[2].length; }
          else if (k === 22) sum += s.replaceAll(rx, 'xx').length;
          else if (k === 25) sum += +contains(rx, s);
          else if (k === 9 || k === 10) {
            const m = rx.exec(s);
            if (m) sum += (k === 9 ? m[2] : m.groups.id).length;
          } else sum += +rx.test(s);
        }
      }
    }
    return sum;
  }
  return cases.map((_, i) => run(i)).join(',');
})()
