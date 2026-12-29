const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {validate,subtitles,local}=require('./render.cjs');
const sample=require('./sample.json');
test('fictional example has five ordered cues and a pullback at 16s',()=>{
  assert.equal(validate(sample),sample);
  assert.equal(subtitles(sample).match(/-->/g).length,5);
  assert.match(subtitles(sample),/00:00:16,000 --> 00:00:19,850/);
});
test('rejects no-approval, missing provenance, invalid highlight and short beats',()=>{
  const x=structuredClone(sample);
  x.fictional=false;
  assert.throws(()=>validate(x),/approved/);
  const y=structuredClone(sample);
  y.beats[0].record='crop.png';y.beats[0].highlight=[.8,.1,.5,.4];
  assert.throws(()=>validate(y),/Highlight/);
  const z=structuredClone(sample);z.beats[0].at=5;
  assert.throws(()=>validate(z),/timing/);
});
test('accepts media inside story, rejects URL and sibling symlink',()=>{
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'branch-test-'));
  try{
    const dir=fs.realpathSync(fs.mkdirSync(path.join(root,'story'),{recursive:true}));
    fs.writeFileSync(path.join(root,'outside.jpg'),'test');
    fs.writeFileSync(path.join(dir,'inside.jpg'),'test');
    fs.symlinkSync(path.join(root,'outside.jpg'),path.join(dir,'linked.jpg'));
    assert.equal(local(dir,'inside.jpg'),path.join(dir,'inside.jpg'));
    assert.throws(()=>local(dir,'https://example.com/image.jpg'),/relative/);
    assert.throws(()=>local(dir,'linked.jpg'),/private story folder/);
  }finally{fs.rmSync(root,{recursive:true,force:true});}
});
