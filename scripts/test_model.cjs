"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {fit,predict}=require("../site/model.js");
const fixture={teams:{A:"A",B:"A",C:"B"},games:Array.from({length:30},(_,i)=>i%2?{home:"A",away:"B",hs:5,as:1}:{home:"B",away:"C",hs:4,as:2})};
const m=fit(fixture);
assert(m.rating.A>m.rating.B&&m.rating.B>m.rating.C);
assert(Math.abs(Object.values(m.rating).reduce((a,b)=>a+b,0))<1e-8);
const p=predict(m,"A","B"),q=predict(m,"B","A");
assert.equal(p.home+p.tie+p.away,100);
assert(p.home>p.away);
assert(Math.abs(p.home-q.away)<=1);
assert(Math.abs(p.tie-q.tie)<=1);
assert.equal(predict(m,"A","Unknown"),null);
assert.equal(predict(fit({teams:fixture.teams,games:[]}),"A","B"),null);
const leagueFile=path.join(__dirname,"../site/league.json");
if(fs.existsSync(leagueFile)){
 const data=JSON.parse(fs.readFileSync(leagueFile,"utf8"));
 const model=fit(data);
 assert(model.count>=90);
 for(const g of data.games.filter(g=>g.hs===null)){
  const p=predict(model,g.home,g.away);
  assert(p&&p.home+p.tie+p.away===100);
  assert(Object.values(p).every(v=>Number.isInteger(v)&&v>=0&&v<=100));
 }
 console.log("Validated model on "+model.count+" completed league games.");
}
console.log("Rating model tests passed.");
