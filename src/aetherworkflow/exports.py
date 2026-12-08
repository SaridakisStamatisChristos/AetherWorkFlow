"""Explicit no-clobber export; native bytes never change scientific identity."""
import csv,io,os,tempfile
from pathlib import Path
from .store import _safe,_syncdir,_case_unique
from .canonical import sha

def write_export(path,raw):
    path=_case_unique(_safe(Path(os.path.abspath(os.fspath(path)))))
    if path.exists():raise FileExistsError("export destination exists; choose a new path")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".export-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        # Same-filesystem no-clobber publication; refuse filesystems without support.
        os.link(tmp,path);_syncdir(path.parent)
        return {"path":str(path),"size":len(raw),"sha256":sha(raw)}
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def artifact_export(store,digest,path,*,format="native",null_token=None,allow_formula_text=False):
    ref=store.ref(digest);v=store.read(ref)
    if format=="native":
        raw=store.read_blob(ref.digest,ref.size)
        warning=None
    elif format=="csv":
        if ref.schema_.kind!="table":raise ValueError("CSV export requires a typed table")
        if type(null_token) is not str or len(null_token)>64:raise ValueError("explicit CSV null token required")
        output=io.StringIO(newline="");writer=csv.writer(output,lineterminator="\n")
        writer.writerow(v.column_names)
        for row in v.to_pylist():
            record=[]
            for name in v.column_names:
                x=row[name]
                token=null_token if x is None else ("true" if x is True else "false" if x is False else str(x))
                if x is not None and token==null_token:raise ValueError("CSV null token collides with real value")
                if isinstance(x,str) and x.lstrip().startswith(("=","+","-","@")) and not allow_formula_text:
                    raise ValueError("formula-like literal requires explicit allow_formula_text; prefer native export")
                record.append(token)
            writer.writerow(record)
        raw=output.getvalue().encode("utf-8")
        warning="CSV is a text representation, not an Arrow identity. Keep returned schema and null token; spreadsheet applications may interpret formula-like text and round int64."
    else:raise ValueError("unsupported artifact export format")
    return {**write_export(path,raw),"format":format,"reference":ref.document(),"null_token":null_token if format=="csv" else None,"warning":warning}
