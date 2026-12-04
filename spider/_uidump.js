'use strict';
// 解析 UI dump：列出所有带 text 的节点及坐标
const fs = require('fs');
const xml = fs.readFileSync(process.argv[2] || '/dev/stdin', 'utf-8');
const re = /<node[^>]*?text="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/g;
let m;
while ((m = re.exec(xml)) !== null) {
  const [, text, x1, y1, x2, y2] = m;
  if (text) console.log(`${text} @ ${(+x1 + +x2) / 2},${(+y1 + +y2) / 2}`);
}
