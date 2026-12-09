"""Bounded inert server-side drafts, independent of active controller writes."""
import os,re,tempfile,threading,time
from pathlib import Path
from .store import _safe
from .canonical import canonical,loads

class DraftStore:
    def __init__(self,root):
        self.root=_safe(Path(root)/"drafts");self.root.mkdir(exist_ok=True);self.lock=threading.Lock()
    def path(self,id):
        if not isinstance(id,str) or not re.fullmatch(r"[a-f0-9]{32}",id):raise ValueError("invalid draft ID")
        return _safe(self.root/(id+".json"))
    def save(self,id,project):
        p=self.path(id)
        if not isinstance(project,dict) or not isinstance(project.get("nodes"),list) or not isinstance(project.get("graph_id"),str):raise ValueError("draft structure")
        data=canonical({"id":id,"updated":time.time(),"project":project})
        if len(data)>2*1024*1024:raise ValueError("draft too large")
        with self.lock:
            if not p.exists() and len(list(self.root.glob("*.json")))>=100:raise ValueError("draft quota reached")
            fd,temp=tempfile.mkstemp(dir=self.root,prefix=".draft-")
            try:
                with os.fdopen(fd,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
                os.replace(temp,p)
            finally:
                if os.path.exists(temp):os.unlink(temp)
        return {"id":id,"saved":True}
    def read(self,id):
        p=self.path(id)
        if not p.is_file() or p.stat().st_size>2*1024*1024:raise ValueError("draft missing or too large")
        return loads(p.read_bytes())
    def list(self):
        results=[]
        for p in self.root.glob("*.json"):
            d=self.read(p.stem);results.append({"id":d["id"],"updated":d["updated"],"graph_id":d["project"]["graph_id"],"base":d["project"].get("revision")})
        return sorted(results,key=lambda d:d["updated"],reverse=True)
