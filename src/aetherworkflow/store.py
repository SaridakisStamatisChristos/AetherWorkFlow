"""Single local controller and immutable content-addressed artifacts."""
import contextlib
import os
import sqlite3
import stat
import re
import tempfile
import uuid
from pathlib import Path
from .canonical import canonical, loads, sha, digest
from .contracts import ArtifactRef, Workflow, Layout, Schema
from .artifacts import encode, decode, MAX_ARTIFACT, MAX_INPUT
from .errors import ResourceRefused

QUOTA = 1024**3

class Conflict(ValueError):
    pass

class IntegrityError(ValueError):
    pass

class BusyError(RuntimeError):
    pass

def _safe(p):
    # Portable filesystem names: reject Windows device aliases and alternate streams.
    for name in p.parts[1:] if p.anchor else p.parts:
        if name.endswith((".", " ")) or ":" in name or re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",name.split(".",1)[0].rstrip(" ")):
            raise IntegrityError("nonportable path component: "+name)
    for part in (p, *p.parents):
        try:
            s=part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&0x400:
            raise IntegrityError("symlink/reparse point refused: "+str(part))
    return p

def _case_unique(path):
    """Refuse an existing case-equivalent alias at an explicitly selected leaf.
    This is portable name policy, not protection from hostile filesystem races.
    """
    if path.parent.is_dir():
        matches=[entry.name for entry in path.parent.iterdir() if entry.name.casefold()==path.name.casefold()]
        if any(name!=path.name for name in matches):
            raise IntegrityError("case-colliding path: "+str(path))
    return path

def _hex(value):
    if type(value) is not str or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("invalid digest")
    return value

def _syncdir(path):
    if os.name!="nt":
        fd=os.open(path,os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

class Store:
    def __init__(self,root,*,initialize=True,quota=QUOTA):
        if type(quota) is not int or not 1<=quota<=QUOTA:
            raise ValueError("invalid quota")
        self.root=_case_unique(_safe(Path(os.path.abspath(os.fspath(root)))))
        self.quota=quota
        self.db=self.root/"state.sqlite"
        self.blobs=self.root/"blobs"/"sha256"
        self.staging=self.root/"staging"
        self._owner=False
        if initialize:
            self.root.mkdir(parents=True,exist_ok=True)
            with self.owner():
                for p in (self.blobs,self.staging,self.root/"backup",self.root/"exports",self.root/"requests",self.root/"quarantine"):
                    _safe(p).mkdir(parents=True,exist_ok=True)
                with self.connection() as c:
                    v=c.execute("PRAGMA user_version").fetchone()[0]
                    if v not in (0,1,2,3,4,5):
                        raise IntegrityError("unsupported database schema")
                    c.executescript("""
                    BEGIN IMMEDIATE;
                    CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY, graph_id TEXT NOT NULL, parent TEXT REFERENCES revisions(id), semantic_digest TEXT NOT NULL, layout_digest TEXT NOT NULL, workflow BLOB NOT NULL, layout BLOB NOT NULL);
                    CREATE TABLE IF NOT EXISTS heads(graph_id TEXT PRIMARY KEY, revision TEXT NOT NULL REFERENCES revisions(id));
                    CREATE TABLE IF NOT EXISTS artifacts(semantic_digest TEXT PRIMARY KEY, raw_digest TEXT NOT NULL, reference BLOB NOT NULL);
                    CREATE TABLE IF NOT EXISTS origins(id TEXT PRIMARY KEY, semantic_digest TEXT NOT NULL REFERENCES artifacts(semantic_digest), origin TEXT NOT NULL);
                    COMMIT;
                    """)
                    from .ledger import SCHEMA_SQL
                    c.executescript("BEGIN IMMEDIATE;"+SCHEMA_SQL+"COMMIT;")
                    c.execute("BEGIN IMMEDIATE")
                    if "worker_meta" not in {r[1] for r in c.execute("PRAGMA table_info(attempts)")}:
                        c.execute("ALTER TABLE attempts ADD COLUMN worker_meta BLOB")
                    c.execute("PRAGMA user_version=3");c.commit()
                    from .cache import SCHEMA_SQL as CACHE_SQL
                    c.executescript("BEGIN IMMEDIATE;"+CACHE_SQL+"PRAGMA user_version=4; COMMIT;")
                    from .bundles import SCHEMA_SQL as BUNDLE_SQL
                    c.executescript("BEGIN IMMEDIATE;"+BUNDLE_SQL+"PRAGMA user_version=5; COMMIT;")
                from .ledger import RunLedger
                RunLedger(self).recover()
        elif not _safe(self.db).is_file():
            raise IntegrityError("project database missing")

    @contextlib.contextmanager
    def owner(self):
        if self._owner:
            raise BusyError("nested controller ownership")
        p=_safe(self.root/"controller.lock")
        with p.open("a+b") as f:
            if f.seek(0,os.SEEK_END)==0:
                f.write(b"0");f.flush()
            f.seek(0)
            try:
                if os.name=="nt":
                    import msvcrt
                    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as exc:
                raise BusyError("another controller owns project") from exc
            self._owner=True
            try:
                yield self
            finally:
                self._owner=False
                f.seek(0)
                if os.name=="nt":
                    msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
                else:
                    fcntl.flock(f.fileno(),fcntl.LOCK_UN)

    @contextlib.contextmanager
    def connection(self):
        c=sqlite3.connect(_safe(self.db),isolation_level=None,timeout=3)
        c.row_factory=sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA busy_timeout=3000")
            yield c
        finally:
            c.close()

    @contextlib.contextmanager
    def transaction(self):
        if not self._owner:
            raise BusyError("write requires controller ownership")
        with self.connection() as c:
            c.execute("PRAGMA synchronous=FULL")
            c.execute("BEGIN IMMEDIATE")
            try:
                yield c
                c.commit()
            except BaseException:
                c.rollback()
                raise

    def read_blob(self,raw_digest,size):
        p=_safe(self.blobs/_hex(raw_digest))
        if not p.is_file() or p.stat().st_size!=size or size>MAX_ARTIFACT:
            raise IntegrityError("artifact missing or size mismatch")
        with p.open("rb") as f:
            b=f.read(MAX_ARTIFACT+1)
        if len(b)!=size or sha(b)!=raw_digest:
            raise IntegrityError("artifact hash mismatch")
        return b

    def publish(self,ref,raw,*,repair=False):
        if not self._owner:
            raise BusyError("publication requires controller ownership")
        decode(ref,raw)
        p=_safe(self.blobs/ref.digest)
        bad=None
        if p.exists():
            try:
                self.read_blob(ref.digest,ref.size)
                return None
            except IntegrityError:
                if not repair:raise
                if p.stat().st_size>MAX_ARTIFACT:
                    raise ResourceRefused("corrupt artifact too large to retain safely")
                with p.open("rb") as f:bad=f.read(MAX_ARTIFACT+1)
                if len(bad)>MAX_ARTIFACT:raise ResourceRefused("corrupt artifact retention limit")
        total=sum(_safe(q).stat().st_size for directory in (self.blobs,self.root/"quarantine") for q in directory.iterdir() if q.is_file())
        if total+ref.size>self.quota:
            raise ResourceRefused("project artifact quota exceeded")
        repair_info=None
        if bad is not None:
            q=_safe(self.root/"quarantine"/(uuid.uuid4().hex+"-"+ref.digest+".corrupt"))
            with q.open("xb") as f:
                f.write(bad);f.flush();os.fsync(f.fileno())
            _syncdir(q.parent)
            repair_info={"raw_digest":ref.digest,"corrupt_sha256":sha(bad),"retained":q.name,"size":len(bad)}
        fd,temp=tempfile.mkstemp(prefix="blob-",dir=_safe(self.staging))
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
            os.replace(temp,p)
            _syncdir(self.blobs)
            return repair_info
        finally:
            if os.path.exists(temp):
                os.unlink(temp)

    def register(self,c,ref,origin):
        if not self._owner:
            raise BusyError("registration requires controller ownership")
        self.read_blob(ref.digest,ref.size)
        data=canonical(ref.document())
        existing=c.execute("SELECT reference FROM artifacts WHERE semantic_digest=?",(ref.semantic_digest,)).fetchone()
        if existing and existing[0]!=data:
            raise IntegrityError("semantic reference collision")
        c.execute("INSERT OR IGNORE INTO artifacts VALUES(?,?,?)",(ref.semantic_digest,ref.digest,data))
        c.execute("INSERT INTO origins VALUES(?,?,?)",(uuid.uuid4().hex,ref.semantic_digest,origin))

    def put(self,value,schema,origin="sdk"):
        ref,raw=encode(value,schema)
        with self.owner():
            self.publish(ref,raw)
            with self.transaction() as c:
                self.register(c,ref,origin)
        return ref

    def ingest(self,path):
        p=_case_unique(_safe(Path(os.path.abspath(os.fspath(path)))))
        if not p.is_file():
            raise ValueError("input must be a regular file")
        if p.stat().st_size>MAX_INPUT:
            raise ValueError("input byte limit")
        with p.open("rb") as f:
            data=f.read(MAX_INPUT+1)
        if len(data)>MAX_INPUT:
            raise ValueError("input byte limit")
        return self.put(data,Schema(kind="raw",dtype="bytes"),"file:"+p.name)

    def ref(self,semantic_digest):
        with self.connection() as c:
            r=c.execute("SELECT reference FROM artifacts WHERE semantic_digest=?",(_hex(semantic_digest),)).fetchone()
        if not r:
            raise IntegrityError("unknown semantic artifact")
        ref=ArtifactRef.model_validate(loads(r[0]))
        if ref.semantic_digest!=semantic_digest:
            raise IntegrityError("artifact index mismatch")
        return ref

    def read(self,ref):
        ref=ArtifactRef.model_validate(ref.document()) if isinstance(ref,ArtifactRef) else self.ref(ref)
        return decode(ref,self.read_blob(ref.digest,ref.size))

    def save(self,wf,layout=None,expected_revision=None,*,_fault_hook=None):
        wf=Workflow.model_validate(wf.document())
        layout=Layout() if layout is None else Layout.model_validate(layout.document())
        if set(layout.node_positions)-{n.id for n in wf.nodes}:
            raise ValueError("unknown layout node")
        wd=canonical(wf.document());ld=canonical(layout.document())
        revision=uuid.uuid4().hex
        with self.owner(),self.transaction() as c:
            row=c.execute("SELECT revision FROM heads WHERE graph_id=?",(wf.graph_id,)).fetchone()
            parent=row[0] if row else None
            if parent!=expected_revision:
                raise Conflict("stale revision: current="+str(parent))
            if _fault_hook:_fault_hook("before_insert")
            c.execute("INSERT INTO revisions VALUES(?,?,?,?,?,?,?)",(revision,wf.graph_id,parent,wf.semantic_digest,sha(ld),wd,ld))
            if _fault_hook:_fault_hook("after_insert")
            c.execute("INSERT INTO heads VALUES(?,?) ON CONFLICT(graph_id) DO UPDATE SET revision=excluded.revision",(wf.graph_id,revision))
            if _fault_hook:_fault_hook("before_commit")
        if _fault_hook:_fault_hook("after_commit")
        return self.revision(revision)

    def revision(self,revision):
        with self.connection() as c:
            r=c.execute("SELECT * FROM revisions WHERE id=?",(revision,)).fetchone()
        if not r:
            raise ValueError("unknown revision")
        wf=Workflow.model_validate(loads(r["workflow"]))
        layout=Layout.model_validate(loads(r["layout"]))
        if wf.semantic_digest!=r["semantic_digest"] or digest(layout.document())!=r["layout_digest"]:
            raise IntegrityError("revision digest mismatch")
        return {"id":r["id"],"parent":r["parent"],"semantic_digest":r["semantic_digest"],"layout_digest":r["layout_digest"],"workflow":wf,"layout":layout}

    def restore(self,revision,expected_revision):
        r=self.revision(revision)
        return self.save(r["workflow"],r["layout"],expected_revision)

    def orphan_inventory(self):
        with self.connection() as c:
            referenced={r[0] for r in c.execute("SELECT raw_digest FROM artifacts")}
        return sorted(p.name for p in self.blobs.iterdir() if p.is_file() and p.name not in referenced)

    def backup(self):
        with self.owner():
            dest=_safe(self.root/"backup"/(uuid.uuid4().hex+".sqlite"))
            with self.connection() as source,contextlib.closing(sqlite3.connect(dest)) as target:
                source.backup(target)
                if target.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                    raise IntegrityError("backup integrity failure")
            return dest
