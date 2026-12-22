#!/usr/bin/env python3
"""Recreate the project-authored ARM local tuning stub and verify shipped bytes.
This generates only the small instruction/data patch, not a full executable.
No vendor binary is needed; verify_patches.py checks the full original ABI/build.
"""
import argparse
import struct
import hashlib
from pathlib import Path
from prepare_sd import ROOT
B=0xcd830
# Fixed ARM32 instruction generator. No runtime assembly, no interpreter/cross-compiler required.
class Asm:
 def __init__(self):self.words=[];self.labels={};self.fix=[];self.strings={}
 def pc(self):return B+4*len(self.words)
 def label(self,n):assert n not in self.labels;self.labels[n]=self.pc()
 def emit(self,w):self.words.append(w)
 def call(self,t):self.branch(t,link=True)
 def branch(self,t,cond=14,link=False):self.fix.append(('b',len(self.words),t,(cond,link)));self.emit(0)
 def load(self,r,s):self.strings.setdefault(s,None);self.fix.append(('ldr',len(self.words),s,r));self.emit(0)
 def mov(self,r,n):assert 0<=n<=255;self.emit(0xe3a00000|(r<<12)|n)
 def mv(self,r,n):self.emit(0xe1a00000|(r<<12)|n)
 def cmp(self,r,n):self.emit(0xe3500000|(r<<16)|n)
 def finish(self):
  code_size=4*len(self.words); tail=bytearray()
  for s in self.strings:
   while len(tail)%4:tail.append(0)
   self.strings[s]=B+code_size+len(tail);tail+=s.encode()+b'\0'
  for kind,i,t,arg in self.fix:
   pc=B+4*i
   if kind=='b':
    addr=self.labels[t] if isinstance(t,str) else t;delta=addr-(pc+8);assert delta%4==0 and -(1<<25)<=delta<(1<<25)
    cond,link=arg;self.words[i]=(cond<<28)|0xa000000|(int(link)<<24)|((delta//4)&0xffffff)
   else:
    addr=self.strings[t];d=addr-(pc+8);assert 0<=d<=1020 and d%4==0
    # ADD Rd, PC, #d. A rotated ARM immediate accepts aligned offsets up to 1020.
    self.words[i]=0xe28f0000|(arg<<12)|0xf00|(d//4)
  return struct.pack('<%dI'%len(self.words),*self.words)+tail,code_size
A=Asm()
# preserve r4-r8, lr; stack 8-byte aligned. fopen failure must not block streaming.
A.emit(0xe92d41f0); A.emit(0xe24dd008)
A.load(0,'/tmp/lsc3/native-tuning.txt');A.load(1,'w');A.call(0x81bd0);A.mv(4,0)
# day/night first so ISP switches before applying effects. Native enum 1=day, 2=night.
def value(key,limit,skip):
 A.load(0,key);A.call('read');A.cmp(0,limit);A.branch(skip,8);A.mv(5,0)
def log(fmt):
 A.load(1,fmt);A.call('log')
value('lsc_day_night',2,'flicker');A.cmp(0,0);A.branch('flicker',0);A.call(0xb439c);A.mv(6,0);log('DAY_NIGHT requested=%d native_rc=%d\n')
A.label('flicker');A.load(0,'lsc_anti_flicker');A.call('read');A.cmp(0,50);A.emit(0x1350003c);A.branch('brightness',1);A.mv(5,0);A.call(0xcb73c)
A.mov(0,7);A.mv(1,13);A.call(0xc3fc0);A.emit(0xe59d6000);log('ANTI_FLICKER requested=%d sdk_hz=%d\n')
for name,fn,effect,next_name in [('brightness',0xcb878,1,'contrast'),('contrast',0xcb8c0,3,'sharpness'),('sharpness',0xcb908,4,'mic')]:
 A.label(name);value('lsc_'+name,100,next_name);A.call(fn)
 A.mov(0,effect);A.mv(1,13);A.call(0xc3fc0);A.emit(0xe59d6000);A.emit(0xe2866032)
 log(name.upper()+' requested=%d sdk_value=%d\n')
A.label('mic');value('lsc_mic_volume',10,'speaker');A.call(0xa8e68);A.mv(0,13);A.call(0xa8f14);A.emit(0xe59d6000);log('MIC_VOLUME requested=%d sdk_value=%d\n')
A.label('speaker');value('lsc_speaker_volume',10,'done');A.call(0xa8d78);A.mov(6,0);log('SPEAKER_VOLUME requested=%d\n')
A.label('done');A.cmp(4,0);A.branch('capture',0);A.mv(0,4);A.load(1,'NATIVE_TUNING_COMPLETE=1\n');A.call(0x817b0);A.mv(0,4);A.call(0x8220c)
A.label('capture');A.call(0xccfbc);A.emit(0xe28dd008);A.emit(0xe8bd81f0)
# read hardware key with default -1. Ignore unavailable values; validated input is 0..max.
A.label('read');A.emit(0xe92d4010);A.emit(0xe24dd008);A.mv(1,0);A.mov(0,1);A.mv(2,13);A.emit(0xe3e03000);A.emit(0xe58d3000);A.call(0x8b350);A.emit(0xe59d0000);A.emit(0xe28dd008);A.emit(0xe8bd8010)
# log tail call; r1 format/r2/r3 arguments prepared, r4=FILE*. Return silently on fopen failure.
A.label('log');A.cmp(4,0);A.emit(0x012fff1e);A.mv(0,4);A.mv(2,5);A.mv(3,6);A.branch(0x817b0)
blob,codesize=A.finish();print('stub size',len(blob),'code',codesize,'original section 932 bytes')
assert len(blob)<=932

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, help='Optional new output patch (must not already exist)')
args=parser.parse_args()
shipped=(ROOT/'sd/control/native-tuning.patch').read_bytes()
assert blob==shipped, 'Generated stub differs from shipped data'
print('Verified native-tuning.patch SHA-256:',hashlib.sha256(blob).hexdigest())
if args.output is not None:
    with args.output.open('xb') as f: f.write(blob)
