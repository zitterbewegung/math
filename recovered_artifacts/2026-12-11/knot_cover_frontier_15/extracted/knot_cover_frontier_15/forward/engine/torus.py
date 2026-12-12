"""Recognizer for the oriented Clifford-torus coordinate-swap proof rule."""
from math import gcd

def parameters(braid):
    if not isinstance(braid,list) or len(braid)!=2:
        return None
    width,word=braid
    if type(width) is not int or width<2 or not isinstance(word,list):
        return None
    repeats,extra=divmod(len(word),width-1)
    if extra or repeats<2 or gcd(width,repeats)!=1:
        return None
    for position,letter in enumerate(word):
        if type(letter) is not int or letter!=1+position%(width-1):
            return None
    return width,repeats

def swap_certificate(pair):
    if len(pair)!=2:
        return None
    a,b=map(parameters,pair)
    if a is None or b!=a[::-1]:
        return None
    return dict(method="clifford-torus-swap",pair=pair,parameters=list(a),
                isotopy="fix-diagonal-rotate-antidiagonal-by-pi",
                verdict="equivalent")
