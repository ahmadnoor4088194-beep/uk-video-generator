"""CPU renderer: real image motion, fixed typography, timestamp-driven captions.
Input is a reviewed timeline JSON. Missing narration/media blocks final output.
"""
import argparse, bisect, json, math, subprocess
from pathlib import Path
import cv2
cv2.setNumThreads(2)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fish_audio import ROOT,probe,validate_words,ProductionBlocked
CFG=json.loads((ROOT/'17_PROJECT_DATA/settings.json').read_text())
P=CFG['palette']

def font(size,title=False):
    p=ROOT/'11_TEMPLATES/fonts'/('Cinzel.ttf' if title else 'Manrope.ttf')
    f=ImageFont.truetype(str(p),size)
    if not title:
        try:f.set_variation_by_axes([800])
        except Exception:pass
    return f

def fit_lines(text,width,size,title=False,max_lines=2):
    for s in range(size,21,-2):
        f=font(s,title);lines=[];current=''
        if max_lines==2 and f.getlength(text)>width:
            parts=text.split();choices=[]
            for k in range(1,len(parts)):
                a=' '.join(parts[:k]);b=' '.join(parts[k:]);la=f.getlength(a);lb=f.getlength(b)
                if max(la,lb)<=width:choices.append((abs(la-lb),[a,b]))
            if choices:return f,min(choices,key=lambda x:x[0])[1]
        for word in text.split():
            trial=(current+' '+word).strip()
            if f.getlength(trial)>width and current:lines.append(current);current=word
            else:current=trial
        if current:lines.append(current)
        if len(lines)<=max_lines and all(f.getlength(x)<=width for x in lines):return f,lines
    raise ValueError('Text does not fit safe area')

def ornament(d,y,w=1080):
    c=P['gold'];mid=w//2
    d.line([(90,y),(mid-42,y)],fill=c,width=2);d.line([(mid+42,y),(w-90,y)],fill=c,width=2)
    d.polygon([(mid,y-9),(mid+19,y),(mid,y+9),(mid-19,y)],outline=c)
    for side in [-1,1]:
        for k in range(3):
            x=mid+side*(28+k*14);d.arc((x-12,y-7,x+12,y+7),0,180,fill=c,width=1)

def panel(title):
    a=np.zeros((1920,1080,3),np.uint8)
    for y in list(range(320))+list(range(1640,1920)):
        t=(y%320)/320;glow=math.sin(t*math.pi)*.4
        a[y,:,0]=6+int(12*glow);a[y,:,1]=25+int(36*glow);a[y,:,2]=46+int(47*glow)
    im=Image.fromarray(a);d=ImageDraw.Draw(im)
    for y0,y1 in [(22,300),(1656,1900)]:
        d.line([(35,y0),(1045,y0)],fill=P['gold'],width=2)
        d.line([(35,y1),(1045,y1)],fill=P['gold'],width=2)
        for x,sign in [(35,1),(1045,-1)]:
            for y,sy in [(y0,1),(y1,-1)]:
                d.line([(x,y+sy*52),(x,y),(x+sign*64,y)],fill=P['gold'],width=2)
                d.line([(x+sign*8,y+sy*35),(x+sign*8,y+sy*8),(x+sign*42,y+sy*8)],fill=P['gold'],width=1)
                d.ellipse((x+sign*20-4,y+sy*20-4,x+sign*20+4,y+sy*20+4),outline=P['gold'])
    ornament(d,69);ornament(d,1868)
    f,lines=fit_lines(title.upper(),880,60,True)
    gap=f.size+15;top=160-len(lines)*gap/2
    for i,line in enumerate(lines):d.text((540,top+i*gap),line,font=f,fill=P['ivory'],anchor='mt')
    d.line([(0,319),(1080,319)],fill=P['gold'],width=2)
    d.line([(0,1640),(1080,1640)],fill=P['gold'],width=2)
    return np.array(im)

def camera(image,w,h,u,mode='push',focus=(.5,.5),seed=0):
    ih,iw=image.shape[:2];ease=u*u*(3-2*u)
    zoom=1.045+.045*(1-ease if mode=='pull' else ease)
    scale=max(w/iw,h/ih)*zoom
    fx,fy=focus
    cx=iw*fx;cy=ih*fy
    if mode in ('track','drift'):cx+=math.sin((u-.5)*math.pi)*iw*.018
    if mode=='vertical':cy+=(ease-.5)*ih*.045
    # Subpixel vibration affects only the visual, never titles or captions.
    jitter=math.sin(u*19+seed)*.32
    tx=w/2-cx*scale+jitter;ty=h/2-cy*scale+math.sin(u*13+seed)*.25
    tx=min(0,max(w-iw*scale,tx));ty=min(0,max(h-ih*scale,ty))
    out=cv2.warpAffine(image,np.float32([[scale,0,tx],[0,scale,ty]]),(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    if mode=='rack' and u<.18:
        sigma=(.18-u)*10
        if sigma>.1:out=cv2.GaussianBlur(out,(0,0),sigma)
    return out

def atmosphere(frame,t,kind,seed):
    if not kind or kind=='none':return frame
    h,w=frame.shape[:2];rng=np.random.default_rng(seed);layer=frame.copy()
    if kind in ('dust','embers','snow','rain'):
        for i in range(28):
            x=int((rng.random()*w+t*(5 if kind!='rain' else 35))%w)
            y=int((rng.random()*h+t*(40 if kind=='rain' else -12 if kind=='embers' else 7))%h)
            # Keep particle motion towards edges; avoid central faces.
            if .25*w<x<.75*w and .15*h<y<.82*h:continue
            colour=(240,178,96) if kind=='embers' else (190,196,207)
            if kind=='rain':cv2.line(layer,(x,y),(x-3,y+16),colour,1,cv2.LINE_AA)
            else:cv2.circle(layer,(x,y),1 if kind=='dust' else 2,colour,-1,cv2.LINE_AA)
        return cv2.addWeighted(frame,.86,layer,.14,0)
    if kind in ('fog','smoke'):
        yy=np.linspace(0,1,h)[:,None];xx=np.linspace(0,1,w)[None,:]
        alpha=(np.sin(xx*7+t*.08)+1)*.012*np.clip((yy-.55)*2,0,1)
        return np.clip(frame*(1-alpha[:,:,None])+np.array([170,178,185])*alpha[:,:,None],0,255).astype(np.uint8)
    raise ValueError('Unsupported atmosphere: '+kind)

def caption_overlay(words,index,size,short):
    w,h=size;out=Image.new('RGBA',(w,h));d=ImageDraw.Draw(out)
    start=(index//5)*5;group=words[start:start+5]
    text=' '.join(x['text'] for x in group)
    f,lines=fit_lines(text,w-220,50 if short else 45,False)
    y=(1730 if short else h-155)-(len(lines)-1)*32
    cursor=start
    for line in lines:
        parts=line.split();line_width=f.getlength(line);x=(w-line_width)/2
        if not short:d.rounded_rectangle((x-18,y-9,x+line_width+18,y+f.size+15),radius=12,fill=(6,25,46,220))
        for word in parts:
            active=cursor==index;length=f.getlength(word)
            d.text((x,y),word,font=f,fill=P['active'] if active else P['caption'],stroke_width=0)
            if active:d.line([(x,y+f.size+8),(x+length,y+f.size+8)],fill=P['underline'],width=3)
            x+=f.getlength(word+' ');cursor+=1
        y+=f.size+20
    return out

def validate_timeline(project,production=True):
    short=project['format']=='short';duration=project['duration'];scenes=project['scenes'];last=0;prev=None
    if not scenes:raise ValueError('No scenes')
    for s in scenes:
        if abs(s['start']-last)>.04 or s['end']<=s['start']:raise ValueError('Scene timeline gap/overlap')
        if not (ROOT/s['image']).is_file():raise FileNotFoundError(s['image'])
        if s['image']==prev:raise ValueError('Consecutive repeated image')
        if production and not (1.95<=s['end']-s['start']<=2.05 if s.get('montage') else 2.95<=s['end']-s['start']<=4.05):raise ValueError('Scene cadence outside production standard')
        if production and not s.get('narration_reference') and not s.get('montage'):raise ValueError('Scene lacks narration reference')
        prev=s['image'];last=s['end']
    if abs(last-duration)>.04:raise ValueError('Scene duration mismatch')
    if production:
        validate_words(project['words'],duration)
        if not project.get('narration') or not (ROOT/project['narration']).is_file():raise ValueError('Narration missing')
        if not project.get('music') or not (ROOT/project['music']).is_file():raise ValueError('Selected music missing')
        if not project.get('sfx'):raise ValueError('Contextual SFX selection missing')
        for effect in project['sfx']:
            if not (ROOT/effect['path']).is_file():raise FileNotFoundError(effect['path'])
        if not project.get('historical_reviewed'):raise ValueError('Historical review pending')
        duration_ok=35<=duration<=60 if short else (240<=duration<=900 if project.get('production_type')=='batch' else 300<=duration<=360)
        if not duration_ok:raise ValueError('Video duration outside production range')
        for m in project.get('montages',[]):
            if short:raise ValueError('No long montage in Shorts')
            if not 240<=m['start']<=300 or not 10<=m['end']-m['start']<=15:raise ValueError('Montage timing outside sample standard')
            if any(x['start']<m['end'] and x['end']>m['start'] for x in project['words']):raise ValueError('Caption overlaps montage')
        if not short and len(project.get('montages',[]))!=1:raise ValueError('Long sample requires one montage')
    return True

def visual_render(project,path,production=True):
    validate_timeline(project,production)
    short=project['format']=='short';w,h=(1080,1920) if short else (1920,1080);vh=1320 if short else h
    scenes=project['scenes'];starts=[s['start'] for s in scenes];words=project.get('words',[]);word_starts=[x['start'] for x in words]
    base=panel(project['heading']) if short else None
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    preset=project.get('encoder_preset','veryfast')
    if preset not in ('veryfast','superfast'):raise ValueError('Unsupported encoding preset')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','pipe:0','-an','-c:v','libx264','-preset',preset,'-crf','19','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE);cached={};overlay_cache={}
    disclosure=None
    if project.get('visual_disclosure'):
        f=font(21 if short else 22);label=project['visual_disclosure']
        width=round(f.getlength(label))+30
        badge=Image.new('RGB',(width,38),P['navy']);d=ImageDraw.Draw(badge)
        d.text((15,5),label,font=f,fill=P['gold'])
        disclosure=np.asarray(badge)
    def scene_frame(i,t):
        s=scenes[i];p=s['image']
        if p not in cached:
            image=cv2.imread(str(ROOT/p))
            if image is None:raise ValueError('Unreadable image '+p)
            cached[p]=cv2.cvtColor(image,cv2.COLOR_BGR2RGB)
            if len(cached)>4:cached.pop(next(iter(cached)))
        u=np.clip((t-s['start'])/(s['end']-s['start']),0,1)
        return atmosphere(camera(cached[p],w,vh,u,s.get('motion','push'),s.get('focus',[.5,.5]),i),t,s.get('atmosphere','none'),i)
    try:
        for n in range(round(project['duration']*30)):
            t=n/30;i=max(0,bisect.bisect_right(starts,t)-1);s=scenes[i];frame=scene_frame(i,t)
            transition=s.get('transition','dissolve');dt=t-s['start'];length=s.get('transition_seconds',.4)
            if i and dt<length and transition!='cut':
                f=dt/length;prev=scene_frame(i-1,scenes[i-1]['end'])
                if transition=='dark':frame=(prev*(1-2*f) if f<.5 else frame*(2*f-1)).astype(np.uint8)
                else:frame=cv2.addWeighted(prev,1-f,frame,f,0)
            if short:
                canvas=base.copy();canvas[320:1640]=frame;frame=canvas
            if disclosure is not None:
                dh,dw=disclosure.shape[:2];dy=343 if short else 78;dx=50 if short else w-dw-65
                frame[dy:dy+dh,dx:dx+dw]=disclosure
            idx=bisect.bisect_right(word_starts,t)-1
            if idx>=0 and t<words[idx]['end']:
                if idx not in overlay_cache:
                    overlay_cache.clear()
                    overlay_cache[idx]=caption_overlay(words,idx,(w,h),short)
                im=Image.fromarray(frame);im.paste(overlay_cache[idx],(0,0),overlay_cache[idx]);frame=np.asarray(im)
            if not short and t<4:
                im=Image.fromarray(frame);d=ImageDraw.Draw(im);f=font(23,True)
                label=project.get('opening_label','LONDON · 1666')
                d.rounded_rectangle((75,62,650,119),radius=3,fill=P['navy']);d.text((95,77),label,font=f,fill=P['gold']);frame=np.asarray(im)
                if t>.5:
                    im=Image.fromarray(frame);d=ImageDraw.Draw(im)
                    d.rectangle((75,130,1330,330),fill=P['navy'])
                    d.line((75,130,1330,130),fill=P['gold'],width=3)
                    titles=project.get('title_lines',['FOUR DAYS THAT','CHANGED LONDON'])
                    d.text((100,155),titles[0],font=font(52,True),fill=P['ivory'])
                    d.text((100,225),titles[1],font=font(52,True),fill=P['gold'])
                    frame=np.asarray(im)
            if not short:
                for montage in project.get('montages',[]):
                    if montage['start']<=t<montage['start']+2:
                        im=Image.fromarray(frame);d=ImageDraw.Draw(im)
                        d.rectangle((650,440,1270,600),fill=P['navy'])
                        d.text((960,480),project.get('montage_label','AFTER THE FIRE'),font=font(38,True),fill=P['gold'],anchor='mt')
                        frame=np.asarray(im)
            remaining=project['duration']-t
            if not short and remaining<.7:
                navy=np.full_like(frame,(6,25,46))
                frame=cv2.addWeighted(frame,remaining/.7,navy,1-remaining/.7,0)
            process.stdin.write(frame.tobytes())
            if n%900==0:print(f"Rendered {t:.0f}/{project['duration']:.1f} seconds",flush=True)
    finally:
        process.stdin.close()
    if process.wait():raise RuntimeError('FFmpeg visual render failed')
    return path

def mix_audio(project,destination):
    duration=project['duration'];tmp=ROOT/'work'/project.get('id',project.get('format','test'));tmp.mkdir(parents=True,exist_ok=True)
    # Normalise stems independently before applying the requested relative music gain.
    narr=tmp/'narration-normalised.wav';music=tmp/'music-normalised.wav'
    run(['ffmpeg','-v','error','-y','-i',str(ROOT/project['narration']),'-af','loudnorm=I=-18:TP=-2:LRA=9','-ar','48000',str(narr)])
    music_source=ROOT/project['music']
    if project.get('music_sequence'):
        seq=project['music_sequence'];cmd=['ffmpeg','-v','error','-y']
        for item in seq:cmd+=['-i',str(ROOT/item)]
        chain='[0:a][1:a]acrossfade=d=5:c1=tri:c2=tri[m1]'
        for i in range(2,len(seq)):chain+=f';[m{i-1}][{i}:a]acrossfade=d=5:c1=tri:c2=tri[m{i}]'
        music_source=tmp/'music-sequence.wav'
        run(cmd+['-filter_complex',chain,'-map',f'[m{len(seq)-1}]','-ar','48000',str(music_source)])
    run(['ffmpeg','-v','error','-y','-stream_loop','-1','-i',str(music_source),'-t',str(duration),'-af','loudnorm=I=-18:TP=-2:LRA=9','-ar','48000',str(music)])
    cmd=['ffmpeg','-v','error','-y','-i',str(narr),'-i',str(music)]
    for s in project.get('sfx',[]):cmd+=['-i',str(ROOT/s['path'])]
    gain='0.089125' # -21 dB relative to normalised narration
    for m in project.get('montages',[]):
        # Smooth ramps at the montage boundaries; no narration inside the interval.
        a,b=m['start'],m['end'];gain=f'if(between(t,{a},{b}),0.089125+0.33*min(1,min((t-{a})/2,({b}-t)/2)),{gain})'
    filters=[f'[0:a]apad,atrim=0:{duration},asplit=2[n][side]',f"[1:a]volume='{gain}':eval=frame,afade=t=in:d=1.5,afade=t=out:st={max(0,duration-2)}:d=2[m]",'[m][side]sidechaincompress=threshold=0.025:ratio=5:attack=35:release=450[duck]']
    streams='[n][duck]'
    for i,s in enumerate(project.get('sfx',[]),2):
        delay=round(s['start']*1000);filters.append(f'[{i}:a]volume={s.get("gain_db",-24)}dB,adelay={delay}:all=1[s{i}]');streams+=f'[s{i}]'
    filters.append(f'{streams}amix=inputs={2+len(project.get("sfx",[]))}:duration=longest:normalize=0,atrim=0:{duration}[mix]')
    raw=tmp/'mix.wav';run(cmd+['-filter_complex',';'.join(filters),'-map','[mix]','-ar','48000',str(raw)])
    # Two-pass EBU R128 normalisation and true-peak limiting.
    result=subprocess.run(['ffmpeg','-hide_banner','-i',str(raw),'-af','loudnorm=I=-15:TP=-1.5:LRA=9:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    metrics=json.loads(result.stderr[result.stderr.rfind('{'):result.stderr.rfind('}')+1])
    filt='loudnorm=I=-15:TP=-1.5:LRA=9:linear=true:'+':'.join(f'{k}={metrics[v]}' for k,v in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')])
    run(['ffmpeg','-v','error','-y','-i',str(raw),'-af',filt,'-ar','48000',str(destination)])

def run(cmd):subprocess.run(cmd,check=True)

def render(project_path):
    project=json.loads(Path(project_path).read_text());validate_timeline(project)
    kind=project.get('id',project['format'])
    video=visual_render(project,ROOT/f'work/visual-{kind}.mp4');mix=ROOT/f'work/mix-final-{kind}.wav';mix_audio(project,mix)
    output=ROOT/project['output'] if project.get('output') else ROOT/'16_FINAL_EXPORTS/SAMPLES'/('Sample_Short.mp4' if project['format']=='short' else 'Sample_Long.mp4');output.parent.mkdir(parents=True,exist_ok=True)
    run(['ffmpeg','-v','error','-y','-i',str(video),'-i',str(mix),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-t',str(project['duration']),'-movflags','+faststart',str(output)])
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('project');a=p.parse_args();print(render(a.project))
