import {execFileSync} from 'node:child_process';
import {mkdtempSync,readFileSync,existsSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {once} from 'node:events';
import {spawn} from 'node:child_process';
import {createServer} from 'node:http';
import assert from 'node:assert/strict';
const tmp=mkdtempSync(join(tmpdir(),'site-test-'));
const cli=resolve('node_modules/.bin/skills');
for(const prefix of ['/','/lab/']){
  const out=join(tmp,'public');
  const srv=createServer((req,res)=>{
    const url=new URL(req.url,'http://localhost');
    const file=join(out,url.pathname.substring(prefix.length));
    if(!url.pathname.startsWith(prefix)||!existsSync(file)||url.pathname.endsWith('/')){res.writeHead(404).end();return;}
    res.end(readFileSync(file));
  });
  srv.listen(0,'127.0.0.1');await once(srv,'listening');
  const url=`http://127.0.0.1:${srv.address().port}${prefix}`;
  try{
    execFileSync('uv',['run','python','-m','skills_site','build','--source','tests/fixtures','--out',out,'--base-url',url]);
    const run=async (...flags)=>{
      const cwd=mkdtempSync(join(tmp,'work-'));const p=spawn(cli,['add',url,...flags],{cwd,env:{...process.env,HOME:cwd,DISABLE_TELEMETRY:'1',CI:'1'},stdio:['ignore','pipe','pipe']});
      let log='';for(const pipe of [p.stdout,p.stderr])pipe.on('data',b=>log+=b);
      const [code]=await once(p,'close');return {cwd,log,code};
    };
    const list=await run('--list');assert.match(list.log,/hello/);
    const flags=['--skill','hello','--agent','opencode','-y'];
    const installed=await run(...flags);assert.equal(installed.code,0,installed.log);
    const example='.agents/skills/hello/references/example.md';assert.match(readFileSync(join(installed.cwd,example),'utf8'),/traveler/);
    const dir=join(out,'.well-known/agent-skills');const entry=JSON.parse(readFileSync(join(dir,'index.json'))).skills[0];
    writeFileSync(join(dir,entry.url),'tampered');const bad=await run(...flags);assert(!existsSync(join(bad.cwd,example)));assert.match(bad.log,/digest|integrity|sha256/i);
    console.log(prefix,'list, install, digest refusal passed');
  }finally{srv.close()}
}
rmSync(tmp,{recursive:true});
