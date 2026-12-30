// Independent public quote probe. Only fingerprints go to the comparison job.
import {createHash} from 'node:crypto';
import {appendFileSync} from 'node:fs';
const ws=new WebSocket('wss://biquote.io/hubs/tick');
let buffer='', ready=false, samples=[], bad=0, end, ping;
const send=data=>ws.send(JSON.stringify(data)+'\x1e');
const fail=()=>{console.error('Feed check incomplete');process.exit(1)};
setTimeout(fail,65000);
ws.onerror=ws.onclose=fail;
ws.onopen=()=>send({protocol:'json',version:1});
ws.onmessage=({data})=>{
  buffer+=data;
  if(buffer.length>1000000) fail();
  while(buffer.includes('\x1e')){
    const pos=buffer.indexOf('\x1e');
    const msg=JSON.parse(buffer.slice(0,pos));buffer=buffer.slice(pos+1);
    if(msg.error||msg.type===7)fail();
    if(!ready){
      ready=true;
      send({type:1,target:'Subscribe',arguments:[['EURUSD']],invocationId:'1'});
      ping=setInterval(()=>send({type:6}),9000);
      end=setTimeout(()=>{
        console.log('valid ticks',samples.length,'invalid',bad);
        if(samples.length<3||bad)fail();
        appendFileSync(process.env.GITHUB_OUTPUT,'data='+JSON.stringify(samples)+'\n');
        ws.close();process.exit(0);
      },45000);
    }else if(msg.target?.toLowerCase()==='receivetick'){
      const q=msg.arguments[0], t=Date.parse(q.timestamp);
      if(q.symbol!=='EURUSD'||!Number.isFinite(t)||!(q.ask>=q.bid&&q.bid>0)){bad++;continue}
      const id=createHash('sha256').update(JSON.stringify([q.timestamp,q.bid,q.ask])).digest('hex').slice(0,24);
      samples.push([t,id]);
    }
  }
};
