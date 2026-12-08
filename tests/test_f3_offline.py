import os,socket,sys
from pathlib import Path
import pytest
import aetherworkflow

def test_install_and_guard():
    if os.environ.get("AETHER_QUALIFY")!="1":
        # Ordinary developer runs need not enforce the qualification harness.
        return
    assert os.environ["AETHER_OFFLINE_GUARD"]=="1"
    assert Path(aetherworkflow.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    with pytest.raises(PermissionError):socket.getaddrinfo("example.invalid",443)
    with socket.socket() as s:
        with pytest.raises(PermissionError):s.connect(("192.0.2.1",443))
        s.bind(("127.0.0.1",0));s.listen(1)
        with socket.create_connection(s.getsockname(),timeout=3) as c:
            with s.accept()[0] as p:c.sendall(b"ok");assert p.recv(2)==b"ok"
