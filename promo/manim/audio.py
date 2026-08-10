#!/usr/bin/env python3
import argparse, wave
from pathlib import Path
import numpy as np

SR=48000

def env_pulse(n, decay=0.12):
    t=np.arange(n)/SR
    return np.exp(-t/decay)

def add_kick(buf, t0, amp=0.15):
    i=int(t0*SR); n=min(int(0.22*SR),len(buf)-i)
    if n<=0:return
    t=np.arange(n)/SR
    freq=75*np.exp(-t*8)+42
    phase=2*np.pi*np.cumsum(freq)/SR
    buf[i:i+n]+=amp*np.sin(phase)*env_pulse(n,0.08)

def add_tick(buf,t0,amp=0.055,freq=880):
    i=int(t0*SR); n=min(int(0.055*SR),len(buf)-i)
    if n<=0:return
    t=np.arange(n)/SR
    buf[i:i+n]+=amp*np.sin(2*np.pi*freq*t)*env_pulse(n,0.018)

def add_snare(buf,t0,amp=0.055,seed=1):
    i=int(t0*SR); n=min(int(0.12*SR),len(buf)-i)
    if n<=0:return
    rng=np.random.default_rng(seed+int(t0*1000))
    noise=rng.normal(0,1,n)
    buf[i:i+n]+=amp*noise*env_pulse(n,0.035)

def make(slug,duration):
    buf=np.zeros(int((duration+0.15)*SR),dtype=np.float64)
    if slug.startswith('02_'):
        bpm=120; beat=60/bpm
        for k,t in enumerate(np.arange(0,duration,beat)):
            add_kick(buf,float(t),0.13 if k%4==0 else 0.08)
            if k%2==1:add_snare(buf,float(t),0.04)
    elif slug.startswith('03_'):
        bpm=128; beat=60/bpm
        for k,t in enumerate(np.arange(0,duration,beat)):
            add_kick(buf,float(t),0.12)
            if k%2:add_tick(buf,float(t),0.05,1180)
    elif slug.startswith('04_'):
        for t in [1.0,3.1,5.9,9.2,12.0,15.5,18.2]: add_tick(buf,t,0.07,1050)
        for t in np.arange(0,duration,2.0): add_kick(buf,float(t),0.035)
    elif slug.startswith('05_'):
        bpm=90; beat=60/bpm
        for k,t in enumerate(np.arange(0,duration,beat)):
            add_kick(buf,float(t),0.055)
            if k%2:add_tick(buf,float(t)+0.03,0.025,760)
    else:
        bpm=105; beat=60/bpm
        for k,t in enumerate(np.arange(0,duration,beat)):
            add_kick(buf,float(t),0.055 if k%4 else 0.08)
            if k%2:add_tick(buf,float(t),0.022,900)
    t=np.arange(len(buf))/SR
    buf += 0.007*np.sin(2*np.pi*110*t) + 0.004*np.sin(2*np.pi*165*t)
    peak=max(1e-9,float(np.max(np.abs(buf))))
    buf=np.clip(buf/peak*0.72,-1,1)
    return (buf*32767).astype(np.int16)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('slug'); ap.add_argument('duration',type=float); ap.add_argument('out')
    a=ap.parse_args(); audio=make(a.slug,a.duration)
    p=Path(a.out); p.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(audio.tobytes())

if __name__=='__main__': main()
