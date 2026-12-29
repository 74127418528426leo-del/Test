'use strict';
// Sibling modules are trusted only at the recorded versions. No data-driven require().
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
function hash(data) { return crypto.createHash('sha256').update(data).digest('hex'); }
const pins = {
  'foldscript-fast/fast.cjs':'d615071a030b2477ca4f1564a1ad9bef93e8d6ef7a45730613a7dc995b5a154b',
  'foldscript-fast/calibrate.cjs':'7ef14f13644984dd7533d650b0f3e403228bc75df5badd29ec0417bd1fc61053',
  'foldscript-fast/grid.json':'401ba0193a109ed7f07a878b07249225e88ae00e6fb44ba430d957d55b7a695a',
  'foldscript-fast/grid.cjs':'28c65b03bc305785f0becc8a20fb0acb4130f63ea69411309f8fe84b104fdde2',
  'foldscript-fast/orchard.cjs':'3137a3b60a82c4cedde58bd4926c8aa64109f56eb63e03aa42c90100b802d659',
  'foldscript-v5/orchard.json':'8b085f07fe2dc50b55580b72877593a3e307a93ffdbf23a780017215d6756d08',
  'foldscript-v5/src/model.js':'754dbe55055efc2803387e01b0f043e304766b38cfbd54abfdfcf7cdc1e345b2',
  'foldscript-v5/src/gate.js':'0f156dcbbb61f33c9979c9f5094eb53514cb6d6145786926dc61ede38129f91c',
  'foldscript-v5/src/control.js':'4740b1801a068ac7e835b639249d401fc60cd49465de5308725c8414590d0283',
  'foldscript-v5/src/study.js':'38a963cd201fe5d166c531d6b6d8e15f1b804a0c595138531134fb8193acc997'
};
function read(file, limit=100000) {
  const stat = fs.lstatSync(file);
  if (!stat.isFile() || stat.size > limit) throw Error('Expected a small regular file');
  return fs.readFileSync(file);
}
for (const [name, expected] of Object.entries(pins)) {
  if (hash(read(path.join(__dirname,'..',name))) !== expected) throw Error('Check source revision of '+name);
}
const model = require('../foldscript-v5/src/model.js');
const {check} = model;
function exact(obj, names) {
  check(obj && Object.getPrototypeOf(obj) === Object.prototype &&
    JSON.stringify(Object.keys(obj).sort()) === JSON.stringify(names.split(' ').sort()), 'Expected only '+names);
}
function source(file, limit) {
  const bytes=read(file,limit);
  return {data:JSON.parse(bytes.toString('utf8')),sha256:hash(bytes)};
}
const status = Object.freeze({classification:'numerical research only',physicalBuilds:0,inventionCredit:0,certified:false});
module.exports = {
  pins,hash,read,source,exact,model,check,status,
  gate:require('../foldscript-v5/src/gate.js'),study:require('../foldscript-v5/src/study.js'),
  control:require('../foldscript-v5/src/control.js').control,
  fast:require('../foldscript-fast/fast.cjs'),calibration:require('../foldscript-fast/calibrate.cjs'),
  orchard:require('../foldscript-v5/orchard.json'),
  partition:require('../foldscript-fast/orchard.cjs').partition,
  variant:require('../foldscript-fast/grid.cjs').variant
};
