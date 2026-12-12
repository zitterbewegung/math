"""Compare induced free-group automorphisms of equal-width braids."""
def inverse(word):
    return [-x for x in reversed(word)]

def reduced(blocks):
    out=[]
    for word in blocks:
        for x in word:
            if out and out[-1]==-x:out.pop()
            else:out.append(x)
    return out

def action(braid):
    n,word=braid
    images=[[i+1] for i in range(n)]
    for letter in word:
        i=abs(letter)-1
        x,y=images[i:i+2]
        if letter>0:
            images[i:i+2]=[reduced((x,y,inverse(x))),x]
        else:
            images[i:i+2]=[y,reduced((inverse(y),x,y))]
        if sum(map(len,images))>4096:return None
    return images

def artin_proof(pair):
    if pair[0][0]!=pair[1][0]:return None
    images=action(pair[0])
    if images is not None and images==action(pair[1]):
        return dict(method='artin-action',pair=pair,images=images,verdict='equivalent')
