"""Qualification-only Python socket guard. Not an OS sandbox."""
import ipaddress, socket, os
def local(host):
    if host in ("localhost",b"localhost"):return True
    if isinstance(host,bytes):host=host.decode("ascii")
    try:return ipaddress.ip_address(host.split("%",1)[0]).is_loopback
    except (ValueError,TypeError,AttributeError):return False
def check(sock,address):
    if sock.family in (socket.AF_INET,socket.AF_INET6):
        if not isinstance(address,tuple) or not local(address[0]):raise PermissionError("offline qualification: non-loopback socket refused")
    elif hasattr(socket,"AF_UNIX") and sock.family==socket.AF_UNIX:return
    else:raise PermissionError("offline qualification: unsupported socket family")
_connect=socket.socket.connect;_connect_ex=socket.socket.connect_ex;_sendto=socket.socket.sendto;_getaddrinfo=socket.getaddrinfo
def connect(self,address):check(self,address);return _connect(self,address)
def connect_ex(self,address):check(self,address);return _connect_ex(self,address)
def sendto(self,*args):check(self,args[-1]);return _sendto(self,*args)
def getaddrinfo(host,*args,**kwargs):
    if host is not None and not local(host):raise PermissionError("offline qualification: external DNS refused")
    return _getaddrinfo(host,*args,**kwargs)
socket.socket.connect=connect;socket.socket.connect_ex=connect_ex;socket.socket.sendto=sendto;socket.getaddrinfo=getaddrinfo
os.environ["AETHER_OFFLINE_GUARD"]="1"
