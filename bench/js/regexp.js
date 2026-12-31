// Loaded as jsbench setup or Node vm script. One operation processes one
// subject, including exhausting the iterator for global iteration rows.
const rows = [
  [/Error/], [/error/i], [/[A-Z][a-z]+/], [/\d+/], [/warn|Error|debug/], [/^Error/m],
  [/\d{2,4}/], [/\w+:\d+/], [/E.*?:/],
  [/(Error):(\d+)/, r => { const m = r.exec(subject); return m ? m[2].length : 0; }],
  [/(?<key>Error):(?<id>\d+)/, r => { const m = r.exec(subject); return m ? m.groups.id.length : 0; }],
  [/(\d)\1/], [/Error(?=:)/], [/(?<=:)42/], [/\p{Lu}/u],
  [/Error/y, r => { r.lastIndex = 0; return +r.test(subject); }],
  [/\d/g, r => { let n = 0; while (r.test(subject)) n++; return n; }],
  [/Error/g, r => (subject.match(r) || []).length],
  [/\s+/, r => subject.split(r).length],
  [/Error/g, r => subject.replace(r, 'x').length],
  [/[&<>"]/g, r => subject.replace(r, double).length],
  [/(Error):(\d+)/g, r => { let n = 0; for (const m of subject.matchAll(r)) n += m[2].length; return n; }],
  [/Error/g, r => subject.replaceAll(r, 'xx').length],
  [/[a-z]+:Error/], [/Error$/], [/error/i, r => contains(r, subject)],
  [/(Error):(\d+)/g, r => { let n = 0, m; while ((m = r.exec(subject))) n += m.index + m[2].length; return n; }]
];
function contains(pattern, value) { return +pattern.test(value); }
function test(r) { return +r.test(subject); }
function double(x) { return x + x; }
const pad = 'abc.'.repeat(256);
const inputs = ['abc.xyz', 'Error:422 &\nabc:Error', pad + 'abc.xyz', 'Error:422 &\n' + pad + 'abc:Error'];
let subject;
function run(row, repetitions) {
  const pattern = rows[row][0], op = rows[row][1] || test;
  let sum = 0;
  for (let i = 0; i < inputs.length; i++) {
    subject = inputs[i];
    for (let j = 0; j < repetitions; j++) sum += op(pattern);
  }
  return sum;
}
