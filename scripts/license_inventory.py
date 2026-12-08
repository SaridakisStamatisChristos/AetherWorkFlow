"""Record resolved distribution rights metadata and actual notice file hashes."""
import hashlib,importlib.metadata as md,json,sys
from pathlib import Path
out=Path(sys.argv[1])
rows=[]
for d in sorted(md.distributions(),key=lambda d:(d.metadata.get("Name") or "").lower()):
    files=[]
    for f in d.files or []:
        if not any(w in str(f).lower() for w in ("license","licence","notice","copying")):continue
        p=Path(d.locate_file(f))
        if p.is_file():
            files.append({"path":str(f),"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    rows.append({"name":d.metadata.get("Name"),"version":d.version,"license_expression":d.metadata.get("License-Expression"),"license":d.metadata.get("License"),"classifiers":d.metadata.get_all("Classifier") or [],"license_files":files})
out.write_text(json.dumps(rows,indent=2,ensure_ascii=True),encoding="utf-8")
