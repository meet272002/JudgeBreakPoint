import {test} from 'node:test';import assert from 'node:assert/strict';
import {summary,histogram,csv,mean,nextAbove} from './math.ts';
const base={case_id:'SYNTHETIC',candidate_model:'test/c',judge_model:'test/j',candidate_request_fingerprint:'c',judge_request_fingerprint:'j',similarity_request_fingerprint:'s',domain:'TEST',reasoning_type:'TEST',synthetic:true,judge_score:1,raw_cosine_similarity:.6,normalized_similarity:.8,absolute_disagreement:.2,signed_disagreement:.2};
test('strict exploratory threshold and distinct candidate counts',()=>{const result=summary([base,{...base,judge_request_fingerprint:'j2'}],.2);assert.equal(result.high,0);assert.equal(result.candidates,1);assert.equal(result.n,2);assert.equal(result.perfect,2)});
test('histograms include upper edge exactly once',()=>assert.equal(histogram([base],'judge_score').reduce((n,r)=>n+r.count,0),1));
test('signed bins retain negative values',()=>assert.equal(histogram([{...base,signed_disagreement:-.3}],'signed_disagreement',-1,1).reduce((n,r)=>n+r.count,0),1));
test('empty samples have no fabricated mean',()=>assert.equal(mean([]),null));
test('strict shortcut excludes exact threshold with inclusive API bounds',()=>{const delta=.2;const minimum=nextAbove(delta);assert.ok(minimum>delta);assert.equal(minimum-delta,Number.EPSILON/8);assert.equal([delta,minimum,.3].filter(v=>v>=minimum).length,2);assert.equal(nextAbove(0),Number.MIN_VALUE)});
test('CSV escapes quotes and spreadsheet formulas',()=>{const text=csv([{text:'=cmd()',quote:'a"b'}]);assert.ok(text.includes("'=cmd()"));assert.ok(text.includes('a""b'))});
