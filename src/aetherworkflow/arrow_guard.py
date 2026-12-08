"""Bounded Arrow IPC file preflight. Only uncompressed, dictionary-free file batches."""
import struct

def preflight(raw):
    def integer(offset,fmt):
        size=struct.calcsize(fmt)
        if offset<0 or offset+size>len(raw):raise ValueError("Arrow metadata bounds")
        return struct.unpack_from(fmt,raw,offset)[0]
    def field(table,index,lo,hi):
        if not lo<=table<=hi-4:raise ValueError("Arrow flatbuffer table bounds")
        vtable=table-integer(table,"<i")
        if not lo<=vtable<=hi-4:raise ValueError("Arrow vtable bounds")
        size=integer(vtable,"<H")
        if size<4 or vtable+size>hi:raise ValueError("Arrow vtable size")
        off=4+2*index
        if off+2>size:return None
        rel=integer(vtable+off,"<H")
        if rel==0:return None
        p=table+rel
        if not table<=p<hi:raise ValueError("Arrow field bounds")
        return p
    def ptr(p,lo,hi):
        q=p+integer(p,"<I")
        if not lo<=q<=hi-4:raise ValueError("Arrow offset bounds")
        return q
    def vector(table,index,lo,hi,element_size):
        p=field(table,index,lo,hi)
        if p is None:return 0,0
        q=ptr(p,lo,hi);n=integer(q,"<I")
        if q+4+n*element_size>hi:raise ValueError("Arrow vector bounds")
        return q+4,n
    if len(raw)<16 or raw[:6]!=b"ARROW1" or raw[-6:]!=b"ARROW1":raise ValueError("Arrow IPC file magic")
    footer_end=len(raw)-10;size=integer(footer_end,"<i");lo=footer_end-size
    if size<8 or lo<8:raise ValueError("Arrow footer length")
    footer=ptr(lo,lo,footer_end)
    _,dicts=vector(footer,2,lo,footer_end,24)
    if dicts:raise ValueError("Arrow dictionary batches unsupported")
    start,count=vector(footer,3,lo,footer_end,24)
    if count>100000:raise ValueError("Arrow batch count")
    rows=0;last=8
    for j in range(count):
        p=start+24*j;offset=integer(p,"<q");metadata=integer(p+8,"<i");body=integer(p+16,"<q")
        if offset<last or metadata<8 or body<0 or offset+metadata+body>lo:raise ValueError("Arrow block extent")
        last=offset+metadata+body
        prefix=integer(offset,"<i")
        if prefix==-1:mlen=integer(offset+4,"<i");ml=offset+8
        else:mlen=prefix;ml=offset+4
        mh=ml+mlen
        if mlen<8 or mh>offset+metadata:raise ValueError("Arrow message length")
        msg=ptr(ml,ml,mh)
        typ=field(msg,1,ml,mh)
        if typ is None or integer(typ,"<B")!=3:raise ValueError("only Arrow record batch messages admitted")
        p=field(msg,2,ml,mh)
        if p is None:raise ValueError("Arrow missing batch header")
        batch=ptr(p,ml,mh)
        if field(batch,3,ml,mh) is not None:raise ValueError("compressed Arrow batches unsupported")
        if field(batch,4,ml,mh) is not None:raise ValueError("variadic buffers unsupported")
        n=field(batch,0,ml,mh);n=integer(n,"<q") if n is not None else 0
        rows+=n
        if n<0 or rows>100000:raise ValueError("Arrow row limit")
        bs,bn=vector(batch,2,ml,mh,16)
        for k in range(bn):
            q=bs+16*k;o=integer(q,"<q");s=integer(q+8,"<q")
            if o<0 or s<0 or o+s>body:raise ValueError("Arrow buffer extent")
