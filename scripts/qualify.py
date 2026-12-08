"""Build, acquire once, then test an installed wheel with explicit offline guards.

Commands are portable Python subprocess vectors, not shell fragments. Acquisition
and runtime verification are separately labeled in the resulting manifest.
"""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys,tempfile,time,venv
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--sha",required=True)
    parser.add_argument("--benchmark",action="store_true")
    args=parser.parse_args()
    actual=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if actual!=args.sha:raise RuntimeError("qualification source SHA differs from checkout")
    subprocess.run(["git","diff","--quiet"],cwd=ROOT,check=True)
    subprocess.run(["git","diff","--cached","--quiet"],cwd=ROOT,check=True)
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    manifest={"source_sha":args.sha,"platform":platform.platform(),"machine":platform.machine(),
              "processor":platform.processor(),"logical_cpus":os.cpu_count(),"python":sys.version,
              "commands":[],"wheelhouse":{},"screenshots":{},"status":"incomplete",
              "guard_scope":"Python socket methods and DNS in test/child interpreters; browser page request interception; not an OS air gap"}
    env=os.environ.copy()
    for key in ("PYTHONPATH","PYTHONHOME","VIRTUAL_ENV"):env.pop(key,None)
    env["PYTHONNOUSERSITE"]="1";env["PIP_DISABLE_PIP_VERSION_CHECK"]="1"
    env["MPLBACKEND"]="Agg"
    def run(cmd,phase,cwd,extra=None,capture=False):
        cmd=[str(x) for x in cmd]
        row={"phase":phase,"argv":cmd,"cwd":str(cwd)}
        manifest["commands"].append(row);start=time.perf_counter()
        p=subprocess.run(cmd,cwd=cwd,env=extra or env,text=True,stdout=subprocess.PIPE if capture else None,stderr=subprocess.STDOUT if capture else None)
        row.update(exit_code=p.returncode,elapsed_seconds=time.perf_counter()-start)
        if capture:
            print(p.stdout,flush=True)
        if p.returncode:raise subprocess.CalledProcessError(p.returncode,cmd,output=p.stdout)
        return p.stdout if capture else None
    work=Path(tempfile.mkdtemp(prefix="awq-",dir=os.environ.get("RUNNER_TEMP")))
    try:
        dist=work/"dist";wheelhouse=work/"wheels";wheelhouse.mkdir()
        run([sys.executable,"-m","build","--sdist","--wheel","--outdir",dist],"acquisition",ROOT)
        wheel,=dist.glob("*.whl")
        manifest["wheel"]={"filename":wheel.name,"sha256":sha(wheel),"bytes":wheel.stat().st_size}
        source,=dist.glob("*.tar.gz");manifest["sdist"]={"filename":source.name,"sha256":sha(source)}
        shutil.copy2(wheel,out/wheel.name);shutil.copy2(source,out/source.name)
        run([sys.executable,"-m","pip","download","--only-binary=:all:","--dest",wheelhouse,wheel,"pytest>=8,<10","playwright>=1.45,<2"],"acquisition",work)
        manifest["wheelhouse"]={p.name:sha(p) for p in sorted(wheelhouse.glob("*.whl"))}
        venv.EnvBuilder(with_pip=True,clear=True).create(work/"venv")
        py=work/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        clean=env.copy();clean["PIP_NO_INDEX"]="1"
        run([py,"-m","pip","install","--no-index","--find-links",wheelhouse,wheel,"pytest>=8,<10","playwright>=1.45,<2"],"offline_install",work,clean)
        run([py,"-m","pip","check"],"offline_install",work,clean)
        resolved=run([py,"-m","pip","freeze","--all"],"offline_install",work,clean,capture=True)
        (out/"resolved.txt").write_text(resolved,encoding="utf-8")
        manifest["resolved"]=resolved.splitlines()
        run([py,ROOT/"scripts"/"license_inventory.py",out/"license-inventory.json"],"offline_install",work,clean)
        # Browser is acquired before the test network guard is installed.
        env["PLAYWRIGHT_BROWSERS_PATH"]=str(work/"browser")
        browser_cmd=[py,"-m","playwright","install","chromium","--only-shell"]
        if sys.platform.startswith("linux"):browser_cmd.append("--with-deps")
        run(browser_cmd,"acquisition",work,env)
        suite=work/"suite";shutil.copytree(ROOT/"tests",suite/"tests")
        guard=work/"guard";shutil.copytree(ROOT/"scripts"/"offline_guard",guard)
        offline=clean.copy();offline.update(PLAYWRIGHT_BROWSERS_PATH=env["PLAYWRIGHT_BROWSERS_PATH"],PYTHONPATH=str(guard),AETHER_QUALIFY="1",NO_PROXY="127.0.0.1,localhost,::1",no_proxy="127.0.0.1,localhost,::1")
        run([py,"-c","import aetherworkflow,sys,pathlib; p=pathlib.Path(aetherworkflow.__file__).resolve(); assert p.is_relative_to(pathlib.Path(sys.prefix).resolve()); print(p)"],"guarded_runtime",suite,offline)
        doctor=run([py,"-m","aetherworkflow.cli","doctor"],"guarded_runtime",suite,offline,capture=True)
        (out/"doctor.json").write_text(doctor,encoding="utf-8")
        schemas=run([py,"-m","aetherworkflow.cli","schemas"],"guarded_runtime",suite,offline,capture=True)
        (out/"schemas.json").write_text(schemas,encoding="utf-8")
        junit=out/"tests.xml";temp=work/"test-temp"
        try:
            run([py,"-m","pytest","-q","--durations=12","--junitxml",junit,"--basetemp",temp,"tests"],"guarded_runtime",suite,offline)
        finally:
            if junit.exists():
                xml=ET.parse(junit).getroot()
                suites=list(xml.iter("testsuite"))
                manifest["tests"]={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ("tests","failures","errors","skipped")}
            screenshots=out/"screenshots";screenshots.mkdir(exist_ok=True)
            if temp.exists():
                for p in sorted(temp.rglob("*.png")):
                    if p.name not in {"editor.png","success.png","timeout.png","scientific.png","lineage.png","comparison.png","mobile.png","failure.png"}:continue
                    dest=screenshots/(p.parent.name+"-"+p.name);shutil.copy2(p,dest)
                    manifest["screenshots"][dest.name]=sha(dest)
        if manifest["tests"]["skipped"]:raise RuntimeError("mandatory qualification tests skipped")
        if args.benchmark:
            run([py,ROOT/"scripts"/"benchmark.py","--out",out/"benchmarks","--sha",args.sha,"--profile","scoped"],"guarded_benchmarks",suite,offline)
        if args.benchmark:
            import base64
            assets=list((out/"screenshots").glob("*.png"))+[out/"benchmarks"/n for n in ("scientific-chart.png","scientific-graph.svg","benchmarks.json")]+[out/"license-inventory.json"]
            for asset in assets:
                if asset.stat().st_size>2*1024*1024:continue
                payload=base64.b64encode(asset.read_bytes()).decode("ascii")
                for i in range(0,len(payload),8000):print("EVIDENCE64",asset.name,i//8000,payload[i:i+8000],flush=True)
        manifest["status"]="passed"
    except BaseException as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:
        manifest["files"]={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob("*")) if p.is_file() and p.name!="manifest.json"}
        (out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True),encoding="utf-8")
        print("QUALIFICATION_MANIFEST "+json.dumps(manifest,sort_keys=True),flush=True)
        shutil.rmtree(work,ignore_errors=True)

if __name__=="__main__":main()
