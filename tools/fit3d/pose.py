# Raise the mannequin's arms out to the side (A-pose) so it matches the pose the garment was made on.
import numpy as np
def pose_arms(v, angle_deg, joint_x=0.18, joint_y=1.45, fwd_deg=0.0, joint_z=-0.03):
    out=v.copy()
    for side in (1,-1):
        J=np.array([side*joint_x, joint_y]); wrist=np.array([side*0.293, 0.977])
        d0=(wrist-J)/np.linalg.norm(wrist-J)
        rel=v[:,:2]-J; t=rel@d0; perp=np.abs(rel[:,0]*d0[1]-rel[:,1]*d0[0])
        # weight: 0 inside the torso, 1 along the arm, smooth across the shoulder
        w=np.clip((t+0.03)/0.11,0,1); w=w*w*(3-2*w)
        low=v[:,1]<1.33
        # below the armpit the arm hangs free of the body, so any point out past the hip line is arm
        armlow=low&(v[:,1]>0.7)&(v[:,0]*side>0.205)
        shoulder=(~low)&(v[:,0]*side>0.10)
        w=np.where(armlow, w, np.where(shoulder, w*np.clip((0.09-perp)/0.03,0,1), 0.0))
        a=side*np.radians(angle_deg)*w        # rotate up and out
        c,s=np.cos(a),np.sin(a)
        sel=w>0
        out[sel,0]=J[0]+c[sel]*rel[sel,0]-s[sel]*rel[sel,1]
        out[sel,1]=J[1]+s[sel]*rel[sel,0]+c[sel]*rel[sel,1]
        if fwd_deg:   # swing the arm forward a little (around the shoulder, side to side axis)
            b=np.radians(fwd_deg)*w[sel]; cb,sb=np.cos(b),np.sin(b)
            ry=out[sel,1]-J[1]; rz=out[sel,2]-joint_z
            out[sel,1]=J[1]+cb*ry-sb*rz; out[sel,2]=joint_z+sb*ry+cb*rz
    return out
