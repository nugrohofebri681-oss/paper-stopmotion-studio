import sys, cv2, numpy as np
sys.path.insert(0,'.')
from lib.engine import *
from lib.puppet import *
P=build_mender(); G=build_gull()
bg=piece([rect(0,0,800,300)],tex_paper((205,190,160)),res=1,edge='none',seed=1)
poses=[dict(),dict(walk=1,phase=0.8),dict(walk=1,phase=2.4),dict(run=1,phase=1.2,lean=12),dict(sit=1,thighF=80,kneeF=80,thighB=75,kneeB=75,mouth='smile',eyes='happy'),
       dict(eyes='wide',brow='up',mouth='o',hop=4,armF=150,armB=140),dict(eyes='half',mouth='yawn',tilt=20,armF=170,armB=170),dict(brow='angry',mouth='frown',f=-1),
       dict(crouch=0.6,armF=80,brow='worried',mouth='wobble',tilt=-15)]
items=[S(bg,400,150,order=0)]
for i,p in enumerate(poses):
    it,_=mender_items(P,n=5,x=50+i*85,y=200,scale=1.0,**p); items+=it
gi,_=gull_items(G,0,100,280,broken=True); items+=gi
gi,_=gull_items(G,0,250,280,flap=1.0,perched=False,mended=True); items+=gi
cam=Cam(400,180,2.4,0,0)
f=render(items,cam); cv2.imwrite('/tmp/rig.jpg',finish(f,1,vig=0.1)[...,::-1])
