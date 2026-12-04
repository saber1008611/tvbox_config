'use strict';
const fs = require('fs');
for (const [f, c] of [['nc.js', 'NCSpider'], ['uu.js', 'UUSpider'], ['mb.js', 'MBSpider']]) {
  let s = fs.readFileSync(f, 'utf-8');
  s = s.replace(/import \{ Spider \} from 'catvod';/, 'class Spider { constructor(){} }');
  s = s.replace(/export default class (\w+) extends Spider \{/, 'class $1 extends Spider {');
  const Spider = eval(s + '\n' + c + ';');
  const sp = new Spider();
  sp.init('');
  const h = sp.homeContent(false);
  console.log(f, typeof h, h && h.class ? h.class.length + ' classes' : JSON.stringify(h).slice(0, 60));
}
console.log('ALL OBJECTS OK');
