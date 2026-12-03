I=input
_,_,_,E,X,_,_,N=map(int,I().split())
T={E:X}|dict(map(int,I().split())for _ in range(N))
while 1:f,p,d=I().split();f=int(f);print("BWLAOICTK"[f<0 or(int(p)-T[f])*(ord(d[0])-79)<=0::2])
