"""Domain-separated deterministic per-logical-node streams."""
import hashlib
from .canonical import canonical

def resolved_seed(root,node,operation,replicate=None):
    if type(root) is not int or not 0<=root<2**128:
        raise ValueError("invalid root seed")
    b=hashlib.sha256(canonical({"domain":"aetherworkflow.seed.v1","root":root,"node":node,"operation":operation,"replicate":replicate})).digest()
    return [int.from_bytes(b[i:i+4],"little") for i in range(0,32,4)]

def generator(seed):
    import numpy as np
    if type(seed) is not list or len(seed)!=8 or any(type(x) is not int or not 0<=x<2**32 for x in seed):
        raise ValueError("invalid resolved seed")
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(seed)))
