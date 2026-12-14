import test from 'node:test';
import assert from 'node:assert/strict';
import {calculateSettlement, exportSummary} from '../src/lib/settlement.mjs';
const seats=[{id:'a',display_name_snapshot:'Alex'},{id:'b',display_name_snapshot:'Blair'},{id:'c',display_name_snapshot:'Casey'}];
const row=(seat_id,kind,amount_cents,voided=false)=>({seat_id,kind,amount_cents,voided});
test('balanced three-player table yields exact transfers and P&L',()=>{
 const tx=[row('a','buyin',10000),row('b','buyin',10000),row('c','buyin',10000),row('a','cashout',15000),row('b','cashout',0),row('c','cashout',15000)];
 const r=calculateSettlement(seats,tx);
 assert.equal(r.ready,true);assert.equal(r.discrepancy,0);
 assert.deepEqual(r.transfers,[{from:'Blair',to:'Alex',amount:5000},{from:'Blair',to:'Casey',amount:5000}]);
 const str=exportSummary({title:'Friday',currency:'RM',started_at:'2026-01-01T00:00:00Z',status:'closed',stakes:'1/2'},r);
 assert.ok(str.includes('Blair pays Alex: RM 50.00'));assert.ok(str.includes('Alex: In RM 100.00 · Out RM 150.00 · Net +RM 50.00'));
});
test('does not unlock when someone has chips and no cash-out',()=>{
 const r=calculateSettlement(seats,[row('a','buyin',10000),row('b','buyin',10000),row('a','cashout',20000)]);
 assert.equal(r.allOut,false);assert.equal(r.ready,false);assert.equal(r.transfers.length,0);
});
test('unbalanced bank is flagged, not marked ready',()=>{
 const r=calculateSettlement(seats.slice(0,2),[row('a','buyin',10000),row('b','buyin',10000),row('a','cashout',15000),row('b','cashout',2000)]);
 assert.equal(r.allOut,true);assert.equal(r.discrepancy,-3000);assert.equal(r.ready,false);
});
test('voided transactions are not counted and busted players count as cashed out',()=>{
 const r=calculateSettlement(seats.slice(0,2),[row('a','buyin',10000),row('b','buyin',10000),row('b','buyin',5000,true),row('a','cashout',20000),row('b','cashout',0)]);
 assert.equal(r.ready,true);assert.equal(r.totalBuyin,20000);
 assert.deepEqual(r.transfers,[{from:'Blair',to:'Alex',amount:10000}]);
});

test('cash-out is displayed separately from net result, including a zero payout',()=>{
 const r=calculateSettlement(seats.slice(0,2),[
  row('a','buyin',10000),row('b','buyin',10000),
  row('a','cashout',20000),row('b','cashout',0)
 ]);
 const a=r.players.find(p=>p.id==='a');
 const b=r.players.find(p=>p.id==='b');
 assert.equal(a.cashout,20000);assert.equal(a.net,10000);
 assert.equal(b.cashout,0);assert.equal(b.net,-10000);
 const txt=exportSummary({title:'Test',currency:'RM',started_at:'2026-11-24T00:00:00Z',status:'closed',stakes:''},r);
 assert.ok(txt.includes('Alex: In RM 100.00 · Out RM 200.00 · Net +RM 100.00'));
 assert.ok(txt.includes('Blair: In RM 100.00 · Out RM 0.00 · Net -RM 100.00'));
});

import {toCents} from '../src/lib/money.mjs';
test('decimal amounts distinguish blanks from explicit zero and reject ambiguous values',()=>{
  for(const text of ['', ' ', '1e3', '2.123', '-1', '0x10','900719925474099.22']) assert.equal(toCents(text),null);
  for(const [text, cents] of [['0',0],['.05',5],['1.1',110],['19.99',1999]]) assert.equal(toCents(text),cents);
});
test('neither a short nor an overpaid bank publishes partial instructions',()=>{
  for(const payout of [3000,7000]){
    const result=calculateSettlement(seats.slice(0,2),[row('a','buyin',10000),row('b','buyin',10000),row('a','cashout',15000),row('b','cashout',payout)]);
    assert.deepEqual(result.transfers,[]);
    const text=exportSummary({started_at:0},result);
    assert.match(text,/Reconcile/);
    assert.doesNotMatch(text,/ pays |No transfers required/);
  }
});
