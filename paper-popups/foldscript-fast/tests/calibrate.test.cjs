'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {testRepairs}=require('../calibrate.cjs');
test('joint calibration cannot earn tolerance credit from nominal closure alone',()=>{
  const r=testRepairs(),p=r.pivotErrorsOnly;
  assert.equal(r.allErrors.unadjusted.casesWithFailedSamples,18);
  assert.equal(r.allErrors.stopsOnly.casesWithFailedSamples,14);
  assert.equal(p.lengthOnly.offTargetEndpoints,16);
  assert.equal(p.paired.cases,16);
  assert.equal(p.paired.casesWithFailedSamples,0);
  assert.equal(p.paired.offTargetEndpoints,0);
  assert.equal(p.residualLengthError.cases,32);
  assert.equal(p.residualLengthError.casesWithFailedSamples,20);
  assert.equal(p.residualLengthError.offTargetEndpoints,32);
  assert.equal(r.certified,false);
});
