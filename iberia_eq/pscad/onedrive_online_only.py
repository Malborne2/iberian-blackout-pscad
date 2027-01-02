import os,re,subprocess,sys,ctypes
R='C:/Users/Ibrahim/OneDrive - Østfold University College/PhD Projects/PSCAD/Paper_data/v2_runs'
pat=re.compile(r'(v68lim|v76p|v78[gpbq]|v79h|c130|v76kg?b)'); k=ctypes.windll.kernel32; k.GetFileAttributesW.restype=ctypes.c_uint32
ds=[d for d in sorted(os.listdir(R)) if pat.match(d)]; fs=[os.path.join(r,f) for d in ds for r,_,g in os.walk(R+'/'+d) for f in g]
a=[k.GetFileAttributesW(os.path.abspath(f)) for f in fs]; off=sum(bool(x&0x400000) for x in a); unp=sum(bool(x&0x100000) for x in a)
print(len(ds),'folders',len(fs),'files %.1f GB; marked online-only %d; content already off the disk %d'%(sum(map(os.path.getsize,fs))/1e9,unp,off))
if 'do' in sys.argv:
    for d in ds: subprocess.run(['attrib','-P','+U',os.path.abspath(R+'/'+d)+'\\*','/S'],capture_output=True)
    print('marked')
