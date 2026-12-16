"""Minimal OpenCL 1.2 bindings for the volume shader. Windows AMD OpenCL runtime.

No external compute package. Buffers and kernels are owned by one context
manager per frame and released before another Blender process starts.
"""
import ctypes as C
import numpy as np

P, I, U, S, B = C.c_void_p, C.c_int, C.c_uint, C.c_size_t, C.c_uint64


def check(code):
    if code:
        raise RuntimeError(f'OpenCL error {code}')


class CL:
    def __init__(self):
        self.api = C.WinDLL('OpenCL.dll')
        self.objects = []
        self.signatures()
        count = U()
        platforms = (P*16)()
        check(self.api.clGetPlatformIDs(16, platforms, C.byref(count)))
        for platform in platforms[:count.value]:
            found = U()
            devices = (P*32)()
            if self.api.clGetDeviceIDs(platform, 4, 32, devices, C.byref(found)):
                continue
            for device in devices[:found.value]:
                board = C.create_string_buffer(256)
                self.api.clGetDeviceInfo(device, 0x4038, 256, board, None)
                if b'9070 XT' in board.value:
                    self.device = P(device)
                    self.context = self.create('Context', None, 1, C.byref(self.device), None, None)
                    self.queue = self.create('CommandQueue', self.context, self.device, 0)
                    return
        raise RuntimeError('RX 9070 XT not found via AMD OpenCL')

    def signatures(self):
        def bind(name, res, *args):
            fn = getattr(self.api, 'cl'+name)
            fn.argtypes, fn.restype = args, res
        bind('GetPlatformIDs',I,U,P,P)
        bind('GetDeviceIDs',I,P,B,U,P,P)
        bind('GetDeviceInfo',I,P,U,S,P,P)
        bind('CreateContext',P,P,U,P,P,P,P)
        bind('CreateCommandQueue',P,P,P,B,P)
        bind('CreateProgramWithSource',P,P,U,P,P,P)
        bind('BuildProgram',I,P,U,P,P,P,P)
        bind('GetProgramBuildInfo',I,P,P,U,S,P,P)
        bind('CreateKernel',P,P,P,P)
        bind('CreateBuffer',P,P,B,S,P,P)
        bind('CreateImage3D',P,P,B,P,S,S,S,S,S,P,P)
        bind('SetKernelArg',I,P,U,S,P)
        bind('EnqueueNDRangeKernel',I,P,P,U,P,P,P,U,P,P)
        bind('EnqueueReadBuffer',I,P,P,U,S,S,P,U,P,P)
        bind('Finish',I,P)
        for kind in ['MemObject','Kernel','Program','CommandQueue','Context']:
            bind('Release'+kind,I,P)

    def create(self, kind, *args):
        err = I()
        handle = getattr(self.api,'clCreate'+kind)(*args,C.byref(err))
        check(err.value)
        rel = {'Image3D':'MemObject','Buffer':'MemObject','ProgramWithSource':'Program'}.get(kind,kind)
        self.objects.append((getattr(self.api,'clRelease'+rel),handle))
        return P(handle)

    def build(self, text):
        string = C.c_char_p(text.encode('utf8'))
        self.program = pr = self.create('ProgramWithSource',self.context,1,C.byref(string),None)
        code = self.api.clBuildProgram(pr,0,None,b'-cl-std=CL1.2 -cl-fast-relaxed-math',None,None)
        if code:
            log = C.create_string_buffer(16384)
            self.api.clGetProgramBuildInfo(pr,self.device,0x1183,len(log),log,None)
            raise RuntimeError(log.value.decode(errors='replace'))

    def buffer(self, array):
        a = np.ascontiguousarray(array)
        return self.create('Buffer',self.context, 4|32, a.nbytes, a.ctypes.data)

    def empty(self, size):
        return self.create('Buffer',self.context,1,size,None)

    def texture(self, xyz_size, array=None):
        # CL_RGBA, CL_FLOAT. Copy on creation means the numpy source can be freed.
        fmt = (U*2)(0x10b5, 0x10de)
        flags, addr = 1, None
        if array is not None:
            array = np.ascontiguousarray(array, dtype='f')
            assert array.shape == (*xyz_size[::-1],4)
            flags, addr = 4|32, array.ctypes.data
        return self.create('Image3D',self.context,flags,fmt,*xyz_size,0,0,addr)

    def run(self,name,shape,*args):
        fn = self.create('Kernel',self.program,name.encode())
        for i,arg in enumerate(args):
            if isinstance(arg, int):
                arg = I(arg)
            elif isinstance(arg, float):
                arg = C.c_float(arg)
            check(self.api.clSetKernelArg(fn,i,C.sizeof(arg),C.byref(arg)))
        check(self.api.clEnqueueNDRangeKernel(self.queue,fn,len(shape),None,(S*len(shape))(*shape),None,0,None,None))

    def read(self, buf, dest):
        assert dest.flags.c_contiguous
        check(self.api.clEnqueueReadBuffer(self.queue,buf,1,0,dest.nbytes,dest.ctypes.data,0,None,None))
        return dest

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.api.clFinish(self.queue)
        for release,obj in reversed(self.objects):
            release(obj)
        self.objects.clear()

