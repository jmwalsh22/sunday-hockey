/* Opponent-adjusted goal differential, ridge shrinkage, three-way probabilities. */
(function(root){
"use strict";
const isFinal=g=>Number.isInteger(g.hs)&&Number.isInteger(g.as);
function fit(data){
 const names=Object.keys(data.teams), games=data.games.filter(isFinal), n=names.length;
 const index=Object.fromEntries(names.map((t,i)=>[t,i]));
 const valid=games.filter(g=>g.home in index&&g.away in index&&g.home!==g.away);
 const a=Array.from({length:n},(_,i)=>Array.from({length:n+1},(_,j)=>i===j?3:0));
 const counts=Array(n).fill(0);
 for(const g of valid){const i=index[g.home],j=index[g.away],d=g.hs-g.as; a[i][i]++;a[j][j]++;a[i][j]--;a[j][i]--;a[i][n]+=d;a[j][n]-=d;counts[i]++;counts[j]++}
 for(let k=0;k<n;k++){const p=a[k][k];for(let j=k;j<=n;j++)a[k][j]/=p;for(let i=0;i<n;i++){if(i===k)continue;const f=a[i][k];for(let j=k;j<=n;j++)a[i][j]-=f*a[k][j]}}
 const rating=Object.fromEntries(names.map((t,i)=>[t,a[i][n]]));
 const residual=valid.reduce((s,g)=>s+Math.pow(g.hs-g.as-rating[g.home]+rating[g.away],2),0);
 // Conservative residual scale: use residual degrees of freedom and a minimum floor.
 const sigma=Math.max(2,Math.sqrt(residual/Math.max(1,valid.length-n+1)));
 return {rating,sigma,count:valid.length,counts:Object.fromEntries(names.map((t,i)=>[t,counts[i]]))};
}
function cdf(x){const sign=x<0?-1:1,z=Math.abs(x)/Math.sqrt(2),t=1/(1+0.3275911*z);const erf=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-z*z);return (1+sign*erf)/2}
function predict(model,home,away){
 if(!model||model.count<20||model.counts[home]<3||model.counts[away]<3||!Number.isFinite(model.rating[home])||!Number.isFinite(model.rating[away]))return null;
 const mu=model.rating[home]-model.rating[away], s=model.sigma;
 const loss=cdf((-0.5-mu)/s),tie=cdf((0.5-mu)/s)-loss,win=1-loss-tie;
 const raw=[win,tie,loss].map(x=>100*x),whole=raw.map(Math.floor);
 let left=100-whole.reduce((a,b)=>a+b,0);
 const order=[0,1,2].sort((a,b)=>(raw[b]-whole[b])-(raw[a]-whole[a]));for(let i=0;i<left;i++)whole[order[i]]++;
 return {home:whole[0],tie:whole[1],away:whole[2]};
}
const api={fit,predict,isFinal};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.HockeyModel=api;
})(typeof globalThis!=="undefined"?globalThis:this);
