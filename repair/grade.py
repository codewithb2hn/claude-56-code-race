import sys,importlib.util,json,random,copy
s=importlib.util.spec_from_file_location("booking",sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def ref(cap,evs):
    h={};memo={};result=[]
    for t,r,a,c,k,l in evs:
        h={w:(v,e) for w,(v,e) in h.items() if e is None or t<e}
        if r not in memo:
            ok=False
            if a=='hold' and type(k)==type(l)==int and min(k,l)>0 and h.get(c,(0,1))[1]!=None and k+sum(v for w,(v,e) in h.items() if w!=c)<=cap:
                h[c]=(k,t+l);ok=True
            if a=='pay' and c in h and h[c][1]!=None:h[c]=(h[c][0],None);ok=True
            if a=='cancel' and c in h:del h[c];ok=True
            memo[r]=ok
        result.append((memo[r],cap-sum(v for v,e in h.values())))
    return result
def case(i):
    if i==0:return 2,[(0,'a','hold','x',2,3),(1,'b','hold','y',1,3),(3,'c','pay','x',0,0)]
    if i==1:return 3,[(0,'a','hold','x',1,2),(1,'b','hold','x',3,5),(2,'c','pay','x',0,0),(9,'d','hold','y',2,2)]
    if i==2:return 2,[(0,'a','hold','x',2,1),(1,'a','hold','y',9,1),(2,'b','pay','x',0,0)]
    if i==3:return 4,[]
    if i==4:return 4,[(0,str(j),'hold','c',k,l) for j,(k,l) in enumerate([(True,1),(1,False),(2,'3'),(2,0),(None,2),(-1,1),(2,1)])]
    g=random.Random(207+i);ev=[];t=0
    for j in range(240):
        t+=g.randrange(2)
        pick=lambda:g.choice([1,2,3,0,5,-1,True,None,'a'])
        ev.append((t,str(g.randrange(j+1) if g.random()<.3 else j),g.choice(['hold']*5+['pay','cancel','other']),str(g.randrange(4)),pick() if i%2 else g.randint(1,5),pick() if i%2 else g.randint(1,8)))
    return g.randint(2,10),ev
fail=[]
for i in range(25):
    cap,e=case(i); before=copy.deepcopy(e)
    try:
        y=m.reconcile(cap,e); assert y==ref(cap,before) and e==before and isinstance(y,list) and all(type(a)==bool and type(b)==int for a,b in y)
    except Exception:fail.append(i)
print(json.dumps(dict(total=25,passed=25-len(fail),failed=fail)))
