"""Reproduce parameter sweep on macOS using getrusage; binaries/traces live in a temporary directory."""
import bz2, json, re, statistics, subprocess, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'experiments'
configs = [('gshare', (g,)) for g in (8,10,12,13,14,16)]
configs += [('tournament', p) for p in sorted({(g,10,10) for g in (6,9,12,14)} | {(9,l,10) for l in (6,8,10,12,14)} | {(9,10,p) for p in (6,8,10,12,14)})]
configs += [('custom', (n,h,t)) for n,h,t in sorted({(256,h,72) for h in (8,16,24,30)} | {(n,30,72) for n in (64,128,256,512,1024)} | {(256,30,t) for t in (24,48,72,96,128)})]
rows=[]
with tempfile.TemporaryDirectory(prefix='predictor-sweep-') as tmp:
    tmp=Path(tmp)
    traces=[]
    for p in sorted((ROOT/'traces').glob('*.bz2')):
        q=tmp/p.stem; q.write_bytes(bz2.decompress(p.read_bytes())); traces.append(q)
    source=(ROOT/'src/predictor.c').read_text()
    main=(ROOT/'src/main.c').read_text()
    main='#include <sys/resource.h>\n'+main.replace('  // Cleanup', '  struct rusage usage;\n  getrusage(RUSAGE_SELF, &usage);\n  fprintf(stderr, \"%ld maximum resident set size\\n\", usage.ru_maxrss);\n  // Cleanup')
    (tmp/'main.c').write_text(main)
    for method, params in configs:
        s=source
        if method=='custom':
            n,h,t=params
            for name,value in [('CUSTOM_ENTRIES',n),('CUSTOM_HISTORY_BITS',h),('CUSTOM_THRESHOLD',t),('CUSTOM_HISTORY_MASK',f'UINT32_C({(1<<h)-1})')]:
                s=re.sub(r'^#define '+name+r' .*$',f'#define {name} {value}',s,flags=re.M)
            allocated=n*(h+1)+8; logical=n*(h+1)*8+h+32
        elif method=='gshare':
            g,=params; allocated=(1<<g)+8; logical=2*(1<<g)+g
        else:
            g,l,p=params; allocated=2*(1<<g)+(1<<l)+4*(1<<p)+16
            logical=4*(1<<g)+2*(1<<l)+l*(1<<p)+g
        (tmp/'predictor.c').write_text(s)
        subprocess.run(['cc','-O2','-std=c99','-Wall','-Wextra','-Werror','-I',str(ROOT/'src'),str(tmp/'main.c'),str(tmp/'predictor.c'),'-o',str(tmp/'predictor')],check=True)
        option='--'+method+(':'+':'.join(map(str,params)) if method!='custom' else '')
        for trace in traces:
            start=time.perf_counter()
            run=subprocess.run([str(tmp/'predictor'),option,str(trace)],text=True,capture_output=True,check=True)
            branches=int(re.search(r'Branches:\s+(\d+)',run.stdout)[1]); misses=int(re.search(r'Incorrect:\s+(\d+)',run.stdout)[1])
            rss=int(re.search(r'(\d+)\s+maximum resident set size',run.stderr)[1])
            elapsed=time.perf_counter()-start
            rows.append(dict(method=method,params=params,trace=trace.name,branches=branches,misses=misses,rate=100*misses/branches,allocated_state_bytes=allocated,logical_state_bits=logical,peak_rss_bytes=rss,elapsed_seconds=elapsed))
        (OUT/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(method,params,round(statistics.mean(r['rate'] for r in rows[-len(traces):]),4),flush=True)
summary=[]
for method,params in configs:
    group=[r for r in rows if r['method']==method and r['params']==params]
    summary.append(dict(method=method,params=params,mean_rate=statistics.mean(r['rate'] for r in group),allocated_state_bytes=group[0]['allocated_state_bytes'],logical_state_bits=group[0]['logical_state_bits'],peak_rss_bytes=max(r['peak_rss_bytes'] for r in group),seconds=sum(r['elapsed_seconds'] for r in group)))
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
